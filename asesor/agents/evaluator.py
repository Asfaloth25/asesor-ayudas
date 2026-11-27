"""Assessor subagent, one per grant (interface 4). Owner: W3.

facts + the grant's requirement card -> yes/no/unknown per requirement, with the fact ids
that support the mark. The legal text is in the card itself, so retrieval (W2) is optional
here; when `retrieve()` returns chunks they are added as extra context.

Without an LLM (offline / tests) every requirement is `unknown`, which is also the answer the
real assessor must give whenever the facts do not settle a requirement.
"""

from __future__ import annotations

import json
from typing import Literal

from pydantic import BaseModel

from asesor.contracts import FactSheet, Grant, GrantAssessment, RequirementMark
from asesor.llm import LLM
from asesor.rag.retrieve import retrieve

SYSTEM = """Eres un evaluador de requisitos de ayudas públicas españolas.
Recibes los HECHOS que ha contado una persona (cada uno con un id) y los REQUISITOS de una ayuda.
Para cada requisito decide:
- "yes": los hechos muestran claramente que lo cumple.
- "no": los hechos muestran claramente que NO lo cumple.
- "unknown": los hechos no bastan para decidir. Ante la duda, "unknown". Nunca supongas datos
  que la persona no ha dicho.
Usa el texto legal para interpretar y el texto llano para entender. Las cifras del texto llano
son orientativas. Cita en fact_ids los ids de los hechos en que te apoyas (vacío si "unknown").
La explicación, en español sencillo y en una frase, dirigida a la persona (de tú).
Responde SOLO con JSON: {"marks": [{"requirement_id": "...", "mark": "yes|no|unknown",
"fact_ids": ["f1"], "explanation": "..."}]}"""


class _Mark(BaseModel):
    requirement_id: str
    mark: Literal["yes", "no", "unknown"]
    fact_ids: list[str] = []
    explanation: str = ""


class _Reply(BaseModel):
    marks: list[_Mark]


def _unknown(grant: Grant, why: str) -> GrantAssessment:
    return GrantAssessment(
        grant_id=grant.id,
        marks=[
            RequirementMark(requirement_id=r.id, mark="unknown", explanation=why, citation=None)
            for r in grant.requirements
        ],
    )


def card_for_prompt(grant: Grant) -> dict:
    return {
        "ayuda": grant.name,
        "requisitos": [
            {"requirement_id": r.id, "texto_legal": r.legal_text, "texto_llano": r.plain_text}
            for r in grant.requirements
        ],
    }


def facts_for_prompt(facts: FactSheet) -> dict:
    return {"municipio": facts.municipality, "hechos": [{"id": f.id, "texto": f.text} for f in facts.facts]}


def to_assessment(grant: Grant, facts: FactSheet, marks: list[_Mark]) -> GrantAssessment:
    """Model marks -> contract marks: drop unknown ids and invented fact ids, add citations."""
    by_id = {r.id: r for r in grant.requirements}
    fact_ids = {f.id for f in facts.facts}
    out = []
    for m in marks:
        req = by_id.get(m.requirement_id)
        if req is None:
            continue
        cited = [f for f in m.fact_ids if f in fact_ids]
        out.append(
            RequirementMark(
                requirement_id=req.id,
                mark=m.mark,
                fact_ids=cited,
                explanation=m.explanation or "",
                citation=req.citation if m.mark != "unknown" else None,
            )
        )
    return GrantAssessment(grant_id=grant.id, marks=out)


def assess_grant(facts: FactSheet, grant: Grant, llm: LLM | None = None) -> GrantAssessment:
    if llm is None:
        return _unknown(grant, "Evaluador sin modelo (modo offline).")
    if not facts.facts:
        return _unknown(grant, "Aún no nos has contado nada sobre esto.")
    context = [c.text for c in retrieve(grant.id, " ".join(r.plain_text for r in grant.requirements))]
    user = {"hechos": facts_for_prompt(facts), "ayuda": card_for_prompt(grant)}
    if context:
        user["contexto_legal"] = context
    try:
        reply = llm.chat_json(
            [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": json.dumps(user, ensure_ascii=False)},
            ],
            _Reply,
            max_tokens=1500,
        )
    except Exception as e:  # noqa: BLE001 - a failed grant must not sink the whole report
        return _unknown(grant, f"No se pudo evaluar ({type(e).__name__}).")
    return to_assessment(grant, facts, reply.marks)
