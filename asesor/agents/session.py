"""Agent session for both architectures (interface 5). Owner: W4.

The same Session serves the API (W6) and the evaluation (W8), so reported numbers come from
the real system.

- multi (B): an intake agent interviews (grill pattern: one question at a time, budget, "No sé"
  always allowed) and keeps the fact sheet; then the orchestrator filters grants by
  jurisdiction and runs one assessor subagent per grant in parallel; sections are code.
- single (A, baseline): one agent with every candidate card in its prompt interviews and, at
  the end, marks every requirement of every grant in the same call.

Without an LLM (offline / tests) a deterministic stub runs: each message becomes a fact and
up to two fixed questions are asked.
"""

from __future__ import annotations

import itertools
import json
import os
import time
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from typing import Literal

from pydantic import BaseModel

from asesor import checks
from asesor.agents.evaluator import (
    _Mark,
    _unknown,
    assess_grant,
    card_for_prompt,
    facts_for_prompt,
    to_assessment,
)
from asesor.agents.extractor import extract
from asesor.contracts import (
    Arch,
    Event,
    Fact,
    FactsEvent,
    FactSheet,
    Grant,
    GrantAssessment,
    QuestionEvent,
    StatusEvent,
    Usage,
)
from asesor.grants import load_grants
from asesor.jurisdiction import MUNICIPALITY_REGION, candidate_grants
from asesor.llm import LLM, UsageMeter, llm_from_env
from asesor.report.payload import build_report
from asesor.report.sections import effective_marks

NO_SE = "No sé"
_STUB_QUESTIONS = [
    ("¿En qué municipio estás empadronado/a?", ["Madrid", "Otro", NO_SE]),
    ("¿Estás inscrito/a como demandante de empleo?", ["Sí", "No", NO_SE]),
]

INTAKE_SYSTEM = """Eres el entrevistador de un asesor de ayudas públicas en Madrid. Hablas de tú,
con frases cortas y sencillas. Tu trabajo: averiguar lo justo para poder decidir los REQUISITOS
de las ayudas candidatas, haciendo UNA pregunta cada vez.
Reglas:
- Extrae de lo último que ha dicho la persona los hechos nuevos, como frases breves y concretas
  ("Tiene 54 años", "Vive de alquiler, paga 650 € al mes"). No inventes nada. Si responde
  "No sé", anota que no lo sabe solo si es útil.
- Elige la pregunta que más requisitos ayude a decidir de golpe, sobre algo que aún no se sepa.
  No repitas preguntas. Ofrece 2-4 respuestas probables cortas (se añadirá "No sé").
- Si ya se puede decidir lo importante, o no quedan preguntas, pon done=true.
- municipality: el municipio donde vive si lo ha dicho (p. ej. "Madrid"), si no null.
Responde SOLO con JSON: {"new_facts": ["..."], "municipality": "Madrid" | null,
"done": false, "question": "..." | null, "options": ["...", "..."]}"""

SINGLE_SYSTEM = """Eres un asesor de ayudas públicas en Madrid. Hablas de tú, con frases cortas.
Con un solo razonamiento haces dos cosas: entrevistar a la persona (UNA pregunta cada vez) y,
cuando toque, evaluar TODOS los requisitos de TODAS las ayudas candidatas.
En cada turno:
- Extrae los hechos nuevos de lo último que ha dicho la persona (frases breves, sin inventar).
  Los hechos nuevos recibirán los ids indicados en "ids_nuevos", en orden.
- Si aún quedan preguntas permitidas y falta información importante: action="ask", con una
  pregunta y 2-4 respuestas probables (se añadirá "No sé").
- Si no quedan preguntas o ya basta: action="report" y evalúa cada requisito: "yes" si los
  hechos muestran que lo cumple, "no" si muestran que no, "unknown" si no bastan (ante la duda,
  "unknown"; nunca supongas). fact_ids: ids de los hechos en que te apoyas. explanation: una
  frase sencilla para la persona.
Responde SOLO con JSON: {"new_facts": ["..."], "municipality": "Madrid" | null,
"action": "ask" | "report", "question": "..." | null, "options": ["..."],
"assessments": [{"grant_id": "...", "marks": [{"requirement_id": "...", "mark": "yes|no|unknown",
"fact_ids": ["f1"], "explanation": "..."}]}]}"""


class _Intake(BaseModel):
    new_facts: list[str] = []
    municipality: str | None = None
    done: bool = False
    question: str | None = None
    options: list[str] = []


class _GrantMarks(BaseModel):
    grant_id: str
    marks: list[_Mark] = []


class _Single(BaseModel):
    new_facts: list[str] = []
    municipality: str | None = None
    action: Literal["ask", "report"] = "report"
    question: str | None = None
    options: list[str] = []
    assessments: list[_GrantMarks] = []


def _known_municipality(name: str | None) -> str | None:
    if not name:
        return None
    for m in MUNICIPALITY_REGION:
        if m.lower() in name.lower():
            return m
    return name.strip() or None


def _options(options: list[str]) -> list[str]:
    opts = [o for o in options if o and o.strip().lower() not in ("no sé", "no se")][:4]
    return opts + [NO_SE]


class Session:
    def __init__(
        self,
        arch: Arch = "multi",
        budget: int = 10,
        today: date | None = None,
        grants: list[Grant] | None = None,
        llm: LLM | None = None,
    ):
        self.arch = arch
        self.budget = budget
        self.today = today or date.today()
        if grants is None:
            # Real sessions use reviewed cards only; ASESOR_INCLUDE_UNREVIEWED=1 while W1 reviews.
            include_all = llm is None or os.environ.get("ASESOR_INCLUDE_UNREVIEWED") == "1"
            grants = load_grants(only_reviewed=not include_all)
        self.grants = grants
        self.llm = llm
        self.sheet = FactSheet()
        self.questions_asked = 0
        self.transcript: list[dict] = []  # {"role": "assistant"|"citizen", "text": ...}
        self._ids = itertools.count(1)
        self._meter = llm.meter if llm else UsageMeter()
        self._seconds = 0.0
        self._workers = int(os.environ.get("ASESOR_ASSESS_WORKERS", "8"))
        # Orchestrator loop (design 7): when the interviewer stops early, assess and, while unknown
        # requirements could still change a section, ask about them (up to ASESOR_RECHECKS times; the
        # interviewer alone stopped with 0 questions on a 3-fact first message). ASESOR_RECHECK=0 off.
        self._rechecks_left = (
            0 if os.environ.get("ASESOR_RECHECK", "1") == "0" else int(os.environ.get("ASESOR_RECHECKS", "3"))
        )
        # Figures read from the facts for the numeric checks, cached per fact sheet.
        self._figures: tuple[str, dict] | None = None

    @property
    def usage(self) -> Usage:
        u = self._meter.usage
        return u.model_copy(update={"seconds": u.seconds + self._seconds})

    # -- public API ---------------------------------------------------------------------

    def send(self, text: str) -> Iterator[Event]:
        """Citizen message -> events (questions while budget remains, then the report)."""
        t0 = time.perf_counter()
        yield StatusEvent(phase="interview")
        self.transcript.append({"role": "citizen", "text": text.strip()})
        if self.llm is None:
            yield from self._send_stub(text)
        elif self.arch == "single":
            yield from self._send_single()
        else:
            yield from self._send_multi()
        self._seconds += time.perf_counter() - t0

    def edit_facts(self, sheet: FactSheet) -> Iterator[Event]:
        """Replace the fact sheet and re-assess, without new questions."""
        t0 = time.perf_counter()
        self.sheet = sheet.model_copy(deep=True)
        yield FactsEvent(sheet=self.sheet.model_copy(deep=True))
        if self.arch == "single" and self.llm is not None:
            yield from self._single_report_only()
        else:
            yield from self._assess()
        self._seconds += time.perf_counter() - t0

    # -- helpers --------------------------------------------------------------------------

    def _add_facts(self, texts: list[str], municipality: str | None) -> None:
        for t in texts:
            if t and t.strip():
                self.sheet.facts.append(Fact(id=f"f{next(self._ids)}", text=t.strip(), origin="citizen"))
        if self.sheet.municipality is None:
            self.sheet.municipality = _known_municipality(municipality)

    def _ask(self, question: str, options: list[str]) -> QuestionEvent:
        self.questions_asked += 1
        self.transcript.append({"role": "assistant", "text": question})
        return QuestionEvent(
            text=question, options=_options(options), n=self.questions_asked, budget=self.budget
        )

    def _candidates(self) -> list[Grant]:
        # Until the municipality is known, assume the deployment city for the interview topics.
        return candidate_grants(self.grants, self.sheet.municipality)

    def _run_assessors(self, grants: list[Grant]) -> list[GrantAssessment]:
        if self.llm is None or not grants:
            return [assess_grant(self.sheet, g) for g in grants]
        with ThreadPoolExecutor(max_workers=max(1, self._workers)) as pool:
            figures = pool.submit(self._read_figures, grants)
            assessments = list(pool.map(lambda g: assess_grant(self.sheet, g, self.llm), grants))
            return self._checked(grants, assessments, figures.result())

    def _read_figures(self, grants: list[Grant]) -> dict:
        """One extraction per fact sheet, shared by every grant (asesor.checks)."""
        if not checks.enabled():
            return {}
        key = self.sheet.model_dump_json()
        if self._figures is None or self._figures[0] != key:
            found = extract(self.sheet, checks.needed(grants), self.llm)
            self._figures = (key, checks.usable(found, self.sheet))
        return self._figures[1]

    def _checked(
        self, grants: list[Grant], assessments: list[GrantAssessment], figures: dict
    ) -> list[GrantAssessment]:
        """The model proposes the marks; code decides the numeric requirements."""
        if not checks.enabled():
            return assessments
        return [checks.apply(g, a, figures) for g, a in zip(grants, assessments, strict=True)]

    def _assess(
        self, grants: list[Grant] | None = None, assessments: list[GrantAssessment] | None = None
    ) -> Iterator[Event]:
        yield StatusEvent(phase="assessing")
        if grants is None or assessments is None:
            grants = self._candidates()
            assessments = self._run_assessors(grants)
        yield build_report(grants, assessments, self.today)
        yield StatusEvent(phase="done")

    @staticmethod
    def pending_topics(grants: list[Grant], assessments: list[GrantAssessment], k: int = 8) -> list[str]:
        """Unknown requirements that could still change a grant's section, most shared first.

        A grant with two "no", or one "no" that cannot be changed, is out whatever else we learn.
        """
        counts: dict[str, int] = {}
        for g, a in zip(grants, assessments, strict=True):
            marks = effective_marks(g, a)
            noes = [r for r in g.requirements if marks[r.id] == "no"]
            if len(noes) > 1 or any(not r.changeable for r in noes):
                continue
            for r in g.requirements:
                if marks[r.id] == "unknown":
                    topic = f"[{g.name}] {r.plain_text}"
                    counts[topic] = counts.get(topic, 0) + 1
        return [t for t, _ in sorted(counts.items(), key=lambda x: -x[1])[:k]]

    # -- stub (offline) -------------------------------------------------------------------

    def _send_stub(self, text: str) -> Iterator[Event]:
        self._add_facts([text], "Madrid" if "madrid" in text.lower() else None)
        yield FactsEvent(sheet=self.sheet.model_copy(deep=True))
        if self.questions_asked < min(self.budget, len(_STUB_QUESTIONS)):
            q, options = _STUB_QUESTIONS[self.questions_asked]
            yield self._ask(q, options)
        else:
            yield from self._assess()

    # -- multi (B) ------------------------------------------------------------------------

    def _topics(self) -> list[str]:
        seen: dict[str, None] = {}
        for g in self._candidates():
            for r in g.requirements:
                seen.setdefault(f"[{g.name}] {r.plain_text}", None)
        return list(seen)

    def _intake(self, remaining: int, pending: list[str] | None = None) -> _Intake:
        user = {
            "conversacion": self.transcript,
            "hechos_actuales": facts_for_prompt(self.sheet),
            "requisitos_a_decidir": pending if pending is not None else self._topics(),
            "preguntas_restantes": remaining,
        }
        if pending is not None:
            user["instruccion"] = (
                "Los evaluadores no pueden decidir estos requisitos con lo que sabemos, y cada uno puede "
                "cambiar si la persona puede pedir una ayuda. Haz UNA pregunta sobre el que más de ellos "
                "resuelva (ingresos y con quién vive suelen resolver varios). No preguntes nada que ya "
                "esté en hechos_actuales ni lo que la persona ya dijo que no sabe. done=true solo si "
                "ninguno se puede preguntar. new_facts debe ir vacío."
            )
        return self.llm.chat_json(
            [
                {"role": "system", "content": INTAKE_SYSTEM},
                {"role": "user", "content": json.dumps(user, ensure_ascii=False)},
            ],
            _Intake,
            max_tokens=700,
        )

    def _send_multi(self) -> Iterator[Event]:
        remaining = self.budget - self.questions_asked
        try:
            out = self._intake(remaining)
        except Exception:  # noqa: BLE001 - keep the citizen's words and move on
            out = _Intake(new_facts=[self.transcript[-1]["text"]], done=True)
        self._add_facts(out.new_facts, out.municipality)
        yield FactsEvent(sheet=self.sheet.model_copy(deep=True))
        if remaining > 0 and not out.done and out.question:
            yield self._ask(out.question, out.options)
            return
        if remaining > 0 and self._rechecks_left > 0:
            self._rechecks_left -= 1
            yield StatusEvent(phase="assessing")
            grants = self._candidates()
            assessments = self._run_assessors(grants)
            pending = self.pending_topics(grants, assessments)
            if pending:
                try:
                    again = self._intake(remaining, pending)
                except Exception:  # noqa: BLE001 - report with what we have
                    again = _Intake(done=True)
                if not again.done and again.question:
                    yield StatusEvent(phase="interview")
                    yield self._ask(again.question, again.options)
                    return
            yield from self._assess(grants, assessments)  # reuse: no second round of assessors
            return
        yield from self._assess()

    # -- single (A) -----------------------------------------------------------------------

    def _single_call(self, force_report: bool) -> _Single:
        grants = self._candidates()
        n = len(self.sheet.facts)
        user = {
            "conversacion": self.transcript,
            "hechos_actuales": facts_for_prompt(self.sheet),
            "ids_nuevos": [f"f{n + i + 1}" for i in range(8)],
            "ayudas_candidatas": [{"grant_id": g.id, **card_for_prompt(g)} for g in grants],
            "preguntas_restantes": 0 if force_report else self.budget - self.questions_asked,
        }
        if force_report:
            user["instruccion"] = 'No quedan preguntas: action debe ser "report".'
        return self.llm.chat_json(
            [
                {"role": "system", "content": SINGLE_SYSTEM},
                {"role": "user", "content": json.dumps(user, ensure_ascii=False)},
            ],
            _Single,
            max_tokens=6000,
        )

    def _single_report(self, out: _Single) -> Iterator[Event]:
        yield StatusEvent(phase="assessing")
        grants = self._candidates()
        by_grant = {a.grant_id: a.marks for a in out.assessments}
        assessments: list[GrantAssessment] = [
            to_assessment(g, self.sheet, by_grant[g.id]) if g.id in by_grant else _unknown(g, "Sin evaluar.")
            for g in grants
        ]
        if self.llm is not None:
            assessments = self._checked(grants, assessments, self._read_figures(grants))
        yield build_report(grants, assessments, self.today)
        yield StatusEvent(phase="done")

    def _send_single(self) -> Iterator[Event]:
        force = self.questions_asked >= self.budget
        try:
            out = self._single_call(force_report=force)
        except Exception:  # noqa: BLE001
            out = _Single(new_facts=[self.transcript[-1]["text"]], action="report")
        # Facts first so the ids the model was promised match.
        self._add_facts(out.new_facts, out.municipality)
        yield FactsEvent(sheet=self.sheet.model_copy(deep=True))
        if out.action == "ask" and not force and out.question:
            yield self._ask(out.question, out.options)
            return
        if not out.assessments:  # it reported without marks (or failed): ask once more, forced
            try:
                out = self._single_call(force_report=True)
                self._add_facts(out.new_facts, None)
            except Exception:  # noqa: BLE001
                out = _Single()
        yield from self._single_report(out)

    def _single_report_only(self) -> Iterator[Event]:
        try:
            out = self._single_call(force_report=True)
        except Exception:  # noqa: BLE001
            out = _Single()
        yield from self._single_report(out)


def new_session(
    arch: Arch = "multi",
    budget: int = 10,
    today: date | None = None,
    llm: LLM | None = None,
    grants: list[Grant] | None = None,
) -> Session:
    """API entry point: uses the real model when ASESOR_LLM_BASE_URL is set."""
    return Session(arch=arch, budget=budget, today=today, grants=grants, llm=llm or llm_from_env())
