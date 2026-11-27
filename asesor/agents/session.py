"""Agent session for both architectures (interface 5). Owner: W4.

The same Session serves the API (W6) and the evaluation (W8), so reported numbers come from
the real system.

STUB behaviour, enough for W6/W7/W8 to integrate:
- every citizen message becomes one fact;
- "Madrid" in a message sets the municipality;
- asks fixed placeholder questions until min(budget, 2) have been asked, then assesses all
  candidate grants with assess_grant and emits the report.
To do (W4): intake agent (grill pattern), orchestrator with parallel assessors (multi), and
the single-agent baseline (single).
"""

from __future__ import annotations

import itertools
import time
from collections.abc import Iterator
from datetime import date

from asesor.agents.evaluator import assess_grant
from asesor.contracts import (
    Arch,
    Event,
    Fact,
    FactsEvent,
    FactSheet,
    Grant,
    QuestionEvent,
    StatusEvent,
    Usage,
)
from asesor.grants import load_grants
from asesor.jurisdiction import candidate_grants
from asesor.llm import LLM, UsageMeter
from asesor.report.payload import build_report

_STUB_QUESTIONS = [
    ("¿En qué municipio estás empadronado/a?", ["Madrid", "Otro", "No sé"]),
    ("¿Estás inscrito/a como demandante de empleo?", ["Sí", "No", "No sé"]),
]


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
        # STUB: example cards are not reviewed yet, so load them all. Real sessions use
        # load_grants() (reviewed only).
        self.grants = grants if grants is not None else load_grants(only_reviewed=False)
        self.llm = llm
        self.sheet = FactSheet()
        self.questions_asked = 0
        self._ids = itertools.count(1)
        self._meter = llm.meter if llm else UsageMeter()
        self._seconds = 0.0

    @property
    def usage(self) -> Usage:
        u = self._meter.usage
        return u.model_copy(update={"seconds": u.seconds + self._seconds})

    def send(self, text: str) -> Iterator[Event]:
        """Citizen message -> events (questions while budget remains, then the report)."""
        t0 = time.perf_counter()
        yield StatusEvent(phase="interview")
        self.sheet.facts.append(Fact(id=f"f{next(self._ids)}", text=text.strip(), origin="citizen"))
        if self.sheet.municipality is None and "madrid" in text.lower():
            self.sheet.municipality = "Madrid"
        yield FactsEvent(sheet=self.sheet.model_copy(deep=True))
        if self.questions_asked < min(self.budget, len(_STUB_QUESTIONS)):
            q, options = _STUB_QUESTIONS[self.questions_asked]
            self.questions_asked += 1
            yield QuestionEvent(text=q, options=options, n=self.questions_asked, budget=self.budget)
        else:
            yield from self._assess()
        self._seconds += time.perf_counter() - t0

    def edit_facts(self, sheet: FactSheet) -> Iterator[Event]:
        """Replace the fact sheet and re-assess, without new questions."""
        t0 = time.perf_counter()
        self.sheet = sheet.model_copy(deep=True)
        yield FactsEvent(sheet=self.sheet.model_copy(deep=True))
        yield from self._assess()
        self._seconds += time.perf_counter() - t0

    def _assess(self) -> Iterator[Event]:
        yield StatusEvent(phase="assessing")
        grants = candidate_grants(self.grants, self.sheet.municipality)
        assessments = [assess_grant(self.sheet, g) for g in grants]
        yield build_report(grants, assessments, self.today)
        yield StatusEvent(phase="done")


def new_session(arch: Arch = "multi", budget: int = 10, today: date | None = None) -> Session:
    return Session(arch=arch, budget=budget, today=today)
