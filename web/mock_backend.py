"""Demo backend with simulated answers (interface 6), for building and showing the web without the DGX.

    uv run uvicorn web.mock_backend:app --port 8061
    ASESOR_WEB_EXTRA_BACKEND=http://localhost:8061 uv run --group web streamlit run web/app.py

It replays one scripted interview (preset «Madre sola con 2 hijos»). What is real and what is not:

- Real: the requirement texts and citations (copied from the BOE cards in data/grants, branch W1,
  27/11/2026), the sectioner and the report builder (asesor.report), so sections are computed by
  code exactly as in the real system.
- Scripted: the citizen's answers and the assessor's marks. Every ✓/✗ names the facts it rests
  on; a requirement nobody talked about stays `?`. Editing or deleting a fact turns the marks that
  rested on it back into `?`, which is how "Volver a evaluar" can be shown without a model.

/health says `"demo": true`, so the web labels it «Demo con respuestas simuladas».
`ASESOR_MOCK_DELAY` (seconds, default 0.6) paces the simulated conversation.
"""

from __future__ import annotations

import os
import time
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from asesor.contracts import (
    Event,
    Fact,
    FactsEvent,
    FactSheet,
    Grant,
    GrantAssessment,
    MessageEvent,
    QuestionEvent,
    RequirementMark,
    StatusEvent,
)
from asesor.report.payload import build_report

app = FastAPI(title="Asesor de ayudas (demo con respuestas simuladas)")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST", "PUT"],
    allow_headers=["Content-Type", "ngrok-skip-browser-warning"],
)

CORPUS_DATE = "2026-11-27"
PRESET_ID, PRESET_LABEL = "m1", "Madre sola con 2 hijos"
NARRATIVE = "pues vivo en carabanchel con mis dos crios de 4 y 9, me echaron del super en marzo y ahora estoy de alquiler y no llego"
OPENING_FACTS = [
    ("f1", "Vive en Carabanchel (Madrid)"),
    ("f2", "Vive con sus dos hijos, de 4 y 9 años"),
    ("f3", "La despidieron del supermercado en marzo de 2026"),
    ("f4", "Vive de alquiler"),
    ("f5", "Dice que no llega a fin de mes"),
]


@dataclass(frozen=True)
class Step:
    question: str
    options: list[str]
    answer: str  # what the simulated citizen says
    fact: tuple[str, str]  # (id, text) the interviewer writes down


SCRIPT = [
    Step("¿Cuánto dinero entra en casa al mes, contando todo (sueldos, paro, pensiones, pensión de alimentos)?",
         ["Nada", "Menos de 900 €", "Más de 900 €"], "nada, ahora mismo no cobro nada",
         ("f6", "Ahora mismo no entra ningún ingreso en casa")),
    Step("¿Cuánto tiempo estuviste trabajando en el supermercado?",
         ["Menos de 3 meses", "Entre 3 meses y 1 año", "Más de 1 año"], "unos 8 meses",
         ("f7", "Trabajó unos 8 meses en el supermercado")),
    Step("¿Estás inscrita como demandante de empleo en la oficina de empleo (lo que se suele llamar «apuntarse al paro»)?",
         ["Sí", "No"], "no, no me he apuntado",
         ("f8", "No está inscrita como demandante de empleo")),
    Step("¿El contrato de la luz de tu casa está a tu nombre?",
         ["Sí", "No"], "si, esta a mi nombre",
         ("f9", "El contrato de la luz está a su nombre")),
    Step("¿Tienes la tarifa regulada de la luz (PVPC, la del precio que cambia cada hora)?",
         ["Sí, la regulada", "No, de mercado libre"], "si, la que cambia cada hora",
         ("f10", "Tiene la tarifa regulada de la luz (PVPC)")),
    Step("¿Tienes ahorros o bienes, sin contar tu vivienda, por más de unos 20.000 €?",
         ["Sí", "No"], "No sé",
         ("f11", "No sabe cuánto tiene en ahorros o bienes")),
]  # fmt: skip

# Cards: texts copied from data/grants/estatal/*.yaml (W1, BOE open data, 27/11/2026).
_EST = {"level": "estatal", "region": None, "city": None}
GRANTS = [
    Grant.model_validate(g)
    for g in [
        {
            "id": "es-bono-social-electrico", "name": "Bono Social Eléctrico", "jurisdiction": _EST,
            "official_url": "https://www.bonosocial.gob.es/", "sources": ["boe-rd897-2017-art-3"],
            "requirements": [
                {"id": "titular_suministro", "citation": "boe-rd897-2017-art-3", "changeable": True,
                 "legal_text": "1. [...] tendrá la consideración de consumidor vulnerable la persona titular de un punto de suministro de electricidad en su vivienda habitual que, siendo persona física, [...]",
                 "plain_text": "Que el contrato de la luz de tu casa esté a tu nombre",
                 "how_to_change": "Pide a tu comercializadora un cambio de titular del contrato de la luz a tu nombre"},
                {"id": "tarifa_pvpc", "citation": "boe-rd897-2017-art-3", "changeable": True,
                 "legal_text": "[...] esté acogida al precio voluntario para el pequeño consumidor (PVPC) y cumpla los restantes requisitos del presente artículo.",
                 "plain_text": "Tener la tarifa regulada de la luz (PVPC), no una tarifa de mercado libre",
                 "how_to_change": "Cámbiate a la tarifa PVPC con una comercializadora de referencia (se puede pedir junto con el bono social)"},
                {"id": "requisito_economico_o_social", "citation": "boe-rd897-2017-art-3", "changeable": False,
                 "legal_text": "2. Para que un consumidor de energía eléctrica pueda ser considerado consumidor vulnerable, deberá cumplir alguno de los requisitos siguientes: a) Que su renta o, en caso de formar parte de una unidad de convivencia, la renta conjunta anual de la unidad de convivencia a la que pertenezca sea igual o inferior a 1,5 veces el Indicador Público de Renta de Efectos Múltiples (IPREM) de 14 pagas. [...]",
                 "plain_text": "Tener ingresos bajos (menos de 12.600 € al año si vives solo/a, más si sois varios), o ser familia numerosa, o cobrar el IMV"},
            ],
        },
        {
            "id": "es-inss-ingreso-minimo-vital", "name": "Ingreso Mínimo Vital (IMV)", "jurisdiction": _EST,
            "official_url": "https://www.seg-social.es/wps/portal/wss/internet/Trabajadores/PrestacionesPensionesTrabajadores/65850d68-8d06-4645-bde7-05374ee42ac7",
            "sources": ["boe-imv-art-4", "boe-imv-art-10", "boe-imv-art-11"],
            "requirements": [
                {"id": "edad_o_unidad_convivencia", "citation": "boe-imv-art-4", "changeable": False,
                 "legal_text": "b) Las personas de al menos veintitrés años que no se integren en una unidad de convivencia en los términos establecidos en esta ley, siempre que no estén unidas a otra por vínculo matrimonial o como pareja de hecho [...]",
                 "plain_text": "Vivir con tu familia (unidad de convivencia) o, si vives solo/a, tener al menos 23 años"},
                {"id": "residencia_un_ano", "citation": "boe-imv-art-10", "changeable": False,
                 "legal_text": "a) Tener residencia legal y efectiva en España y haberla tenido de forma continuada e ininterrumpida durante al menos el año inmediatamente anterior a la fecha de presentación de la solicitud.",
                 "plain_text": "Llevar al menos un año viviendo legalmente en España"},
                {"id": "vulnerabilidad_ingresos", "citation": "boe-imv-art-11", "changeable": False,
                 "legal_text": "2. Se apreciará que concurre este requisito cuando el promedio mensual del conjunto de ingresos y rentas anuales computables de la persona beneficiaria individual o del conjunto de miembros de la unidad de convivencia, correspondientes al ejercicio anterior, [...] sea inferior, al menos en 10 euros, a la cuantía mensual de la renta garantizada [...]",
                 "plain_text": "Que los ingresos de tu hogar sean bajos: menos de unos 650 € al mes si vives solo/a, y algo más por cada persona que viva contigo"},
                {"id": "patrimonio", "citation": "boe-imv-art-11", "changeable": False,
                 "legal_text": "3. No se apreciará que concurre este requisito cuando la persona beneficiaria individual sea titular de un patrimonio neto valorado [...] en un importe igual o superior a tres veces la cuantía correspondiente de renta garantizada por el ingreso mínimo vital para una persona beneficiaria individual.",
                 "plain_text": "No tener ahorros ni bienes (sin contar tu vivienda) por valor de unos 23.700 € o más"},
                {"id": "no_administrador_sociedad", "citation": "boe-imv-art-11", "changeable": False,
                 "legal_text": "Igualmente quedarán excluidos del acceso al ingreso mínimo vital [...] las personas [...] que se integren en una unidad de convivencia en la que cualquiera de sus miembros sea administrador de derecho de una sociedad mercantil que no haya cesado en su actividad.",
                 "plain_text": "Que nadie de tu hogar sea administrador de una empresa (sociedad) en activo"},
            ],
        },
        {
            "id": "es-sepe-subsidio-desempleo", "name": "Subsidio por desempleo", "jurisdiction": _EST,
            "official_url": "https://www.sepe.es/HomeSepe/Personas/distributiva-prestaciones/he-perdido-mi-trabajo/subsidio-desempleo.html",
            "sources": ["boe-lgss-art-274", "boe-lgss-art-275"],
            "requirements": [
                {"id": "situacion_de_acceso", "citation": "boe-lgss-art-274", "changeable": False,
                 "legal_text": "a) Haber agotado la prestación por desempleo. [...] b) Encontrarse en situación legal de desempleo sin tener cubierto el periodo mínimo de cotización para tener derecho a la prestación contributiva, siempre que hayan cotizado al menos noventa días.",
                 "plain_text": "Haber agotado el paro, o haberte quedado sin trabajo habiendo cotizado entre 90 días y menos de un año"},
                {"id": "carencia_rentas", "citation": "boe-lgss-art-275", "changeable": False,
                 "legal_text": "2. Además, en la fecha de la solicitud del subsidio se exigirá no tener derecho a la prestación contributiva por desempleo, no encontrase en supuesto de incompatibilidad y carecer de rentas propias, o bien, alternativamente, acreditar responsabilidades familiares.",
                 "plain_text": "Ganar menos de unos 888 € al mes (75 % del salario mínimo de 2025), o que en tu familia los ingresos por persona no pasen de esa cifra"},
                {"id": "inscrito_demandante", "citation": "boe-lgss-art-274", "changeable": True,
                 "legal_text": "4. En todos los casos, el reconocimiento del derecho al subsidio exigirá la inscripción como demandante de empleo, así como la suscripción del acuerdo de actividad regulado en el artículo 3 de la Ley 3/2023, de 28 de febrero.",
                 "plain_text": "Estar apuntado/a al paro como demandante de empleo y firmar el acuerdo de actividad",
                 "how_to_change": "Inscríbete como demandante de empleo en tu oficina de empleo y firma allí el acuerdo de actividad"},
            ],
        },
    ]
]  # fmt: skip

# The assessor's marks after the full interview: (grant, requirement) -> (mark, facts it rests on, why).
# A requirement nobody talked about is `unknown` with no facts.
MARKS: dict[tuple[str, str], tuple[str, list[str], str]] = {
    ("es-bono-social-electrico", "titular_suministro"): ("yes", ["f9", "f4"], "Dijiste que el contrato de la luz está a tu nombre, en la casa donde vives."),
    ("es-bono-social-electrico", "tarifa_pvpc"): ("yes", ["f10"], "Dijiste que tienes la tarifa regulada, la del precio que cambia cada hora."),
    ("es-bono-social-electrico", "requisito_economico_o_social"): ("yes", ["f6"], "Ahora no entra ningún ingreso en casa: estás por debajo del límite."),
    ("es-inss-ingreso-minimo-vital", "edad_o_unidad_convivencia"): ("yes", ["f2"], "Vives con tus dos hijos: formáis una unidad de convivencia."),
    ("es-inss-ingreso-minimo-vital", "residencia_un_ano"): ("unknown", [], "No nos has dicho cuánto tiempo llevas viviendo legalmente en España."),
    ("es-inss-ingreso-minimo-vital", "vulnerabilidad_ingresos"): ("unknown", ["f6", "f7"], "La ley mira los ingresos del año pasado, y en 2025 estuviste trabajando parte del año: falta saber cuánto ganaste."),
    ("es-inss-ingreso-minimo-vital", "patrimonio"): ("unknown", ["f11"], "Dijiste que no sabes cuánto tienes en ahorros o bienes."),
    ("es-inss-ingreso-minimo-vital", "no_administrador_sociedad"): ("unknown", [], "No ha salido en la conversación."),
    ("es-sepe-subsidio-desempleo", "situacion_de_acceso"): ("yes", ["f3", "f7"], "Te despidieron y trabajaste unos 8 meses: más de 90 días cotizados y menos de un año."),
    ("es-sepe-subsidio-desempleo", "carencia_rentas"): ("yes", ["f6"], "Ahora mismo no tienes ingresos propios."),
    ("es-sepe-subsidio-desempleo", "inscrito_demandante"): ("no", ["f8"], "Dijiste «no, no me he apuntado»."),
}  # fmt: skip
SCRIPT_FACTS = dict(OPENING_FACTS + [s.fact for s in SCRIPT])
REGISTERED = ("es-sepe-subsidio-desempleo", "inscrito_demandante")


def _delay() -> None:
    time.sleep(float(os.environ.get("ASESOR_MOCK_DELAY", "0.6")))


def _says_registered(text: str) -> bool:
    t = f" {text.lower()} "
    return ("inscrit" in t or "apuntad" in t) and " no " not in t


def assess(sheet: FactSheet) -> list[GrantAssessment]:
    """Scripted marks, kept only while the facts they rest on are still there, unchanged."""
    present = {f.id: f.text for f in sheet.facts}
    out = []
    for g in GRANTS:
        marks = []
        for r in g.requirements:
            mark, fact_ids, why = MARKS[(g.id, r.id)]
            if mark != "unknown" and any(present.get(i) != SCRIPT_FACTS[i] for i in fact_ids):
                mark, fact_ids, why = (
                    "unknown",
                    [],
                    "Has cambiado o quitado el dato en que se apoyaba esta marca.",
                )
            if (g.id, r.id) == REGISTERED:
                for f in sheet.facts:
                    if _says_registered(f.text):
                        mark, fact_ids, why = "yes", [f.id], f"Has añadido: «{f.text}»."
            marks.append(
                RequirementMark(
                    requirement_id=r.id, mark=mark, fact_ids=[i for i in fact_ids if i in present],
                    explanation=why, citation=r.citation if mark != "unknown" else None,
                )
            )  # fmt: skip
        out.append(GrantAssessment(grant_id=g.id, marks=marks))
    return out


class _Session:
    def __init__(self, budget: int):
        self.budget = budget
        self.asked = 0
        self.sheet = FactSheet()

    def add(self, facts: list[tuple[str, str]]) -> None:
        for fid, text in facts:
            self.sheet.facts.append(Fact(id=fid, text=text, origin="citizen"))
        self.sheet.municipality = "Madrid"


_sessions: dict[str, _Session] = {}


def _get(sid: str) -> _Session:
    if sid not in _sessions:
        raise HTTPException(404, "session not found")
    return _sessions[sid]


def _report(s: _Session) -> Iterator[Event]:
    yield StatusEvent(phase="assessing")
    _delay()
    yield build_report(GRANTS, assess(s.sheet), date.today())
    yield StatusEvent(phase="done")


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
    return {
        "status": "ok", "owner": "maqueta", "model": "respuestas simuladas", "archs": ["multi"],
        "commit": "mock", "demo": True, "free_text": False, "catalog": {"grants": len(GRANTS), "as_of": CORPUS_DATE},
    }  # fmt: skip


@app.get("/presets")
def presets() -> list[dict]:
    return [{"persona_id": PRESET_ID, "label": PRESET_LABEL}]


@app.post("/session")
def create_session(body: NewSession) -> dict:
    sid = uuid.uuid4().hex
    _sessions[sid] = _Session(body.budget)
    return {"session_id": sid}


@app.post("/session/{sid}/message")
def message(sid: str, body: Message) -> StreamingResponse:
    _get(sid)
    note = MessageEvent(
        role="assistant",
        id=uuid.uuid4().hex,
        text="Esto es una demo con respuestas simuladas: solo puede reproducir el perfil de ejemplo. "
        "Para contar tu propia situación hace falta el asesor real.",
    )
    return _sse(iter([note, StatusEvent(phase="done")]))


@app.post("/session/{sid}/simulate")
def simulate(sid: str, body: Simulate) -> StreamingResponse:
    s = _get(sid)
    if body.persona_id != PRESET_ID:
        raise HTTPException(404, "persona not found")

    def events() -> Iterator[Event]:
        _delay()
        yield StatusEvent(phase="interview")
        yield MessageEvent(role="citizen", text=NARRATIVE, id=uuid.uuid4().hex)
        s.add(OPENING_FACTS)
        yield FactsEvent(sheet=s.sheet.model_copy(deep=True))
        for step in SCRIPT[: s.budget]:
            s.asked += 1
            yield QuestionEvent(
                text=step.question, options=[*step.options, "No sé"], n=s.asked, budget=s.budget
            )
            _delay()
            yield MessageEvent(role="citizen", text=step.answer, id=uuid.uuid4().hex)
            s.add([step.fact])
            yield FactsEvent(sheet=s.sheet.model_copy(deep=True))
        yield from _report(s)

    return _sse(events())


@app.put("/session/{sid}/facts")
def facts(sid: str, sheet: FactSheet) -> StreamingResponse:
    s = _get(sid)
    s.sheet = sheet.model_copy(deep=True)

    def events() -> Iterator[Event]:
        yield FactsEvent(sheet=s.sheet.model_copy(deep=True))
        yield from _report(s)

    return _sse(events())
