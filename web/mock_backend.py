"""Mock backend that replays scripted events (interface 6), for building the web without the DGX.

    uv run uvicorn web.mock_backend:app --port 8001
    ASESOR_WEB_EXTRA_BACKEND=http://localhost:8001 uv run --group web streamlit run web/app.py

Everything here is invented example data in the shape of the contracts (asesor.contracts), so
the page can show every state of the mockup: automatic interview, questions with options, the
three report sections, a closed application window and re-assessment after editing facts.
`ASESOR_MOCK_DELAY` (seconds, default 0.6) paces the simulated conversation.
"""

from __future__ import annotations

import os
import time
import uuid
from collections.abc import Iterator

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from asesor.contracts import (
    Event,
    Fact,
    FactsEvent,
    FactSheet,
    Jurisdiction,
    MessageEvent,
    QuestionEvent,
    ReportEvent,
    ReportGrant,
    ReportMark,
    StatusEvent,
)

app = FastAPI(title="Asesor de ayudas (maqueta)")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST", "PUT"],
    allow_headers=["Content-Type", "ngrok-skip-browser-warning"],
)

PRESETS = {
    "m1": ("Madre sola con 2 hijos", "pues vivo en carabanchel con mis dos crios de 4 y 9, me echaron del super en marzo y ahora estoy de alquiler y no llego"),
    "m2": ("Parado mayor de 52", "tengo 55 años, se me acabo el paro hace un mes y nadie me contrata. vivo solo en madrid"),
    "m3": ("Joven de alquiler", "tengo 27 años, trabajo de dependienta y pago 550 de una habitacion en madrid"),
    "m4": ("Pensionista, ingresos bajos", "tengo 71 años, cobro una pension muy pequeña y vivo sola en mi piso en madrid"),
    "m5": ("Migrante, papeles recientes", "llegue hace un año, tengo papeles desde 2025 y vivo en madrid buscando trabajo"),
}  # fmt: skip
QUESTIONS = [
    (
        "¿Estás inscrita como demandante de empleo en la oficina de empleo (lo que se suele llamar «apuntarse al paro»)?",
        ["Sí", "No"],
        "no, no me he apuntado",
        "No está inscrita como demandante de empleo",
        "Inscrita como demandante de empleo",
    ),
    (
        "¿Sabes cuánto tienes ahorrado o en bienes, sin contar tu vivienda?",
        ["Menos de 5.000 €", "Más de 5.000 €"],
        "No sé",
        "No sabe su patrimonio",
        "Patrimonio: {answer}",
    ),
]
OPENING_FACTS = [
    "Vive en Carabanchel (Madrid)",
    "Dos hijos, de 4 y 9 años",
    "Despedida en marzo de 2026",
    "Vive de alquiler",
]


def _delay() -> None:
    time.sleep(float(os.environ.get("ASESOR_MOCK_DELAY", "0.6")))


class _Session:
    def __init__(self, budget: int):
        self.budget = budget
        self.asked = 0
        self.sheet = FactSheet()

    def add(self, texts: list[str]) -> None:
        for t in texts:
            self.sheet.facts.append(Fact(id=f"f{len(self.sheet.facts) + 1}", text=t, origin="citizen"))
        self.sheet.municipality = "Madrid"


_sessions: dict[str, _Session] = {}


def _get(sid: str) -> _Session:
    if sid not in _sessions:
        raise HTTPException(404, "session not found")
    return _sessions[sid]


def _registered(sheet: FactSheet) -> bool:
    for f in sheet.facts:
        t = f.text.lower()
        if ("inscrit" in t or "apuntad" in t) and "no " not in t:
            return True
    return False


def _report(sheet: FactSheet) -> ReportEvent:
    estatal = Jurisdiction(level="estatal")
    cam = Jurisdiction(level="ccaa", region="Comunidad de Madrid")

    def mark(plain, mark, expl, cite="boe-ejemplo", how=None):
        return ReportMark(
            requirement_id=plain.lower().replace(" ", "_")[:30], plain_text=plain,
            legal_text="[Texto literal del artículo: maqueta]", mark=mark, explanation=expl,
            citation=cite if mark != "unknown" else None, how_to_change=how,
        )  # fmt: skip

    registered = _registered(sheet)
    subsidio_marks = [
        mark("Situación legal de desempleo", "yes", "Dijiste que te despidieron en marzo."),
        mark("Responsabilidades familiares", "yes", "Vives con tus dos hijos menores."),
        mark(
            "Inscrita como demandante de empleo",
            "yes" if registered else "no",
            "Has dicho que ya estás inscrita." if registered else "Dijiste «no, no me he apuntado».",
            how="Inscríbete en tu oficina de empleo de la Comunidad de Madrid (cita previa en la sede oficial).",
        ),
    ]
    return ReportEvent(
        grants=[
            ReportGrant(
                grant_id="es-bono-social-electrico", name="Bono Social Eléctrico", jurisdiction=estatal,
                section="puedes", window="permanent", official_url="https://www.bonosocial.gob.es/",
                marks=[
                    mark("Titular del suministro", "yes", "El contrato de la luz está a tu nombre."),
                    mark("Ingresos bajo el umbral", "yes", "Ahora no tienes ingresos."),
                    mark("Vivienda habitual", "yes", "Vives en ese piso."),
                ],
            ),
            ReportGrant(
                grant_id="es-inss-ingreso-minimo-vital", name="Ingreso Mínimo Vital", jurisdiction=estatal,
                section="podrias", window="permanent", official_url="https://www.seg-social.es/",
                marks=[
                    mark("Residencia legal de al menos un año", "yes", "Vives en Madrid desde hace años."),
                    mark("Ingresos del hogar bajos", "yes", "Ahora no tienes ingresos."),
                    mark("Patrimonio bajo el límite", "unknown", "No sabes cuánto tienes ahorrado."),
                ],
            ),
            ReportGrant(
                grant_id="es-sepe-subsidio-desempleo", name="Subsidio por desempleo", jurisdiction=estatal,
                section="puedes" if registered else "casi", window="permanent", official_url="https://www.sepe.es/",
                marks=subsidio_marks,
            ),
            ReportGrant(
                grant_id="cam-ayuda-alquiler", name="Ayuda al alquiler", jurisdiction=cam,
                section="casi", window="closed", official_url="https://www.comunidad.madrid/",
                marks=[
                    mark("Contrato de alquiler a tu nombre", "yes", "Vives de alquiler."),
                    mark("Empadronada en la vivienda", "no", "No nos has dicho que estés empadronada.",
                         how="Empadrónate en tu vivienda en la Oficina de Atención a la Ciudadanía."),
                ],
            ),
        ]
    )  # fmt: skip


def _assess(s: _Session) -> Iterator[Event]:
    yield StatusEvent(phase="assessing")
    _delay()
    yield _report(s.sheet)
    yield StatusEvent(phase="done")


def _turn(s: _Session, text: str, opening: bool) -> Iterator[Event]:
    """One citizen message -> facts, then the next question or the report."""
    yield StatusEvent(phase="interview")
    if opening:
        s.add(OPENING_FACTS)
    elif s.asked:
        _, _, _, no_fact, other_fact = QUESTIONS[s.asked - 1]
        s.add([no_fact if text.strip().lower().startswith("no") else other_fact.format(answer=text.strip())])
    yield FactsEvent(sheet=s.sheet.model_copy(deep=True))
    if s.asked < min(s.budget, len(QUESTIONS)):
        q, options, *_ = QUESTIONS[s.asked]
        s.asked += 1
        yield QuestionEvent(text=q, options=[*options, "No sé"], n=s.asked, budget=s.budget)
    else:
        yield from _assess(s)


def _sse(events: Iterator[Event]) -> StreamingResponse:
    return StreamingResponse(
        (f"data: {e.model_dump_json()}\n\n" for e in events), media_type="text/event-stream"
    )


class NewSession(BaseModel):
    arch: str = "multi"
    budget: int = 10


class Message(BaseModel):
    text: str


class Simulate(BaseModel):
    persona_id: str


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "owner": "maqueta", "model": "guion fijo", "archs": ["multi"], "commit": "mock"}


@app.get("/presets")
def presets() -> list[dict]:
    return [{"persona_id": pid, "label": label} for pid, (label, _) in PRESETS.items()]


@app.post("/session")
def create_session(body: NewSession) -> dict:
    sid = uuid.uuid4().hex
    _sessions[sid] = _Session(body.budget)
    return {"session_id": sid}


@app.post("/session/{sid}/message")
def message(sid: str, body: Message) -> StreamingResponse:
    s = _get(sid)
    return _sse(_turn(s, body.text, opening=not s.sheet.facts))


@app.post("/session/{sid}/simulate")
def simulate(sid: str, body: Simulate) -> StreamingResponse:
    s = _get(sid)
    if body.persona_id not in PRESETS:
        raise HTTPException(404, "persona not found")
    narrative = PRESETS[body.persona_id][1]

    def events() -> Iterator[Event]:
        _delay()
        yield MessageEvent(role="citizen", text=narrative, id=uuid.uuid4().hex)
        text, opening = narrative, True
        while True:
            question = None
            for e in _turn(s, text, opening):
                yield e
                if isinstance(e, QuestionEvent):
                    question = e
            if question is None:
                return
            _delay()
            text, opening = QUESTIONS[question.n - 1][2], False
            yield MessageEvent(role="citizen", text=text, id=uuid.uuid4().hex)

    return _sse(events())


@app.put("/session/{sid}/facts")
def facts(sid: str, sheet: FactSheet) -> StreamingResponse:
    s = _get(sid)
    s.sheet = sheet.model_copy(deep=True)

    def events() -> Iterator[Event]:
        yield FactsEvent(sheet=s.sheet.model_copy(deep=True))
        yield from _assess(s)

    return _sse(events())
