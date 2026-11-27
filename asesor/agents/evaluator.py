"""Assessor subagent, one per grant (interface 4). Owner: W3.

facts + the grant's requirements + legal evidence -> yes/no/unknown per requirement, with the
fact ids that support the mark and a citation.

Evidence (ASESOR_EVIDENCE, the "cards vs RAG vs both" experiment):
- cards: the literal legal text stored in each requirement card;
- rag:   only the plain-language requirement, plus BOE chunks retrieved for it (W2);
- both (default): card text plus retrieved chunks (definitions, exceptions, amounts).

Without an LLM (offline / tests) every requirement is `unknown`, which is also the answer the
real assessor must give whenever the facts do not settle a requirement.
"""

from __future__ import annotations

import json
import os
from typing import Literal

from pydantic import BaseModel

from asesor.contracts import Chunk, FactSheet, Grant, GrantAssessment, RequirementMark
from asesor.llm import LLM
from asesor.rag.retrieve import retrieve

Evidence = Literal["cards", "rag", "both"]
UNSUPPORTED = "Todavía no nos has contado nada que permita decidirlo."
CHUNKS_PER_REQUIREMENT = 2
MAX_CHUNKS = 8

SYSTEM = """Eres un evaluador de requisitos de ayudas públicas españolas.
Recibes los HECHOS que ha contado una persona (cada uno con un id), los REQUISITOS de una ayuda
y, a veces, FRAGMENTOS del BOE (cada uno con un chunk_id).
Para cada requisito decide:
- "yes": los hechos muestran claramente que lo cumple.
- "no": los hechos muestran claramente que NO lo cumple.
- "unknown": los hechos no bastan para decidir. Ante la duda, "unknown". Nunca supongas datos
  que la persona no ha dicho.
Usa el texto legal y los fragmentos para interpretar (definiciones, excepciones) y el texto llano
para entender. Las cifras del texto llano son orientativas. Cita en fact_ids los ids de los
hechos en que te apoyas (vacío si "unknown") y en chunk_id el fragmento del BOE que más te ha
servido, si alguno (si no, null). La explicación, en español sencillo y en una frase, dirigida
a la persona (de tú).
Responde SOLO con JSON: {"marks": [{"requirement_id": "...", "mark": "yes|no|unknown",
"fact_ids": ["f1"], "chunk_id": "..." | null, "explanation": "..."}]}"""


class _Mark(BaseModel):
    requirement_id: str
    mark: Literal["yes", "no", "unknown"]
    fact_ids: list[str] = []
    chunk_id: str | None = None
    explanation: str = ""


class _Reply(BaseModel):
    marks: list[_Mark]


def evidence_mode() -> Evidence:
    mode = os.environ.get("ASESOR_EVIDENCE", "both")
    return mode if mode in ("cards", "rag", "both") else "both"  # type: ignore[return-value]


def _unknown(grant: Grant, why: str) -> GrantAssessment:
    return GrantAssessment(
        grant_id=grant.id,
        marks=[
            RequirementMark(requirement_id=r.id, mark="unknown", explanation=why, citation=None)
            for r in grant.requirements
        ],
    )


def card_for_prompt(grant: Grant, with_legal_text: bool = True) -> dict:
    return {
        "ayuda": grant.name,
        "requisitos": [
            {"requirement_id": r.id, "texto_llano": r.plain_text}
            | ({"texto_legal": r.legal_text} if with_legal_text else {})
            for r in grant.requirements
        ],
    }


def facts_for_prompt(facts: FactSheet) -> dict:
    return {"municipio": facts.municipality, "hechos": [{"id": f.id, "texto": f.text} for f in facts.facts]}


def gather_chunks(grant: Grant, evidence: Evidence) -> list[Chunk]:
    """A few chunks per requirement, deduplicated, capped (hybrid retrieval, W2)."""
    if evidence == "cards":
        return []
    seen: dict[str, Chunk] = {}
    for r in grant.requirements:
        query = r.plain_text if evidence == "rag" else f"{r.plain_text} {r.legal_text}"
        for c in retrieve(grant.id, query, k=CHUNKS_PER_REQUIREMENT):
            seen.setdefault(c.chunk_id, c)
    return list(seen.values())[:MAX_CHUNKS]


def to_assessment(
    grant: Grant,
    facts: FactSheet,
    marks: list[_Mark],
    chunks: list[Chunk] | None = None,
    evidence: Evidence = "both",
) -> GrantAssessment:
    """Model marks -> contract marks: drop unknown ids and invented fact/chunk ids, add citations.

    Citation: the chunk the model pointed at if it was really retrieved, else the card's source
    (not in rag-only mode, where the card text was not shown).
    """
    by_id = {r.id: r for r in grant.requirements}
    fact_ids = {f.id for f in facts.facts}
    chunk_ids = {c.chunk_id for c in chunks or []}
    out = []
    for m in marks:
        req = by_id.get(m.requirement_id)
        if req is None:
            continue
        cited = [f for f in m.fact_ids if f in fact_ids]
        mark, explanation = m.mark, m.explanation or ""
        if mark != "unknown" and not cited:
            # A yes/no must rest on something the citizen said: the model proposes, code checks.
            mark, explanation = "unknown", UNSUPPORTED
        citation = None
        if mark != "unknown":
            if m.chunk_id in chunk_ids:
                citation = m.chunk_id
            elif evidence != "rag":
                citation = req.citation
        out.append(
            RequirementMark(
                requirement_id=req.id,
                mark=mark,
                fact_ids=cited,
                explanation=explanation,
                citation=citation,
            )
        )
    return GrantAssessment(grant_id=grant.id, marks=out)


def assess_grant(
    facts: FactSheet, grant: Grant, llm: LLM | None = None, evidence: Evidence | None = None
) -> GrantAssessment:
    if llm is None:
        return _unknown(grant, "Evaluador sin modelo (modo offline).")
    if not facts.facts:
        return _unknown(grant, "Aún no nos has contado nada sobre esto.")
    evidence = evidence or evidence_mode()
    chunks = gather_chunks(grant, evidence)
    user = {
        "hechos": facts_for_prompt(facts),
        "ayuda": card_for_prompt(grant, with_legal_text=evidence != "rag"),
    }
    if chunks:
        user["fragmentos_boe"] = [{"chunk_id": c.chunk_id, "texto": c.text} for c in chunks]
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
    return to_assessment(grant, facts, reply.marks, chunks, evidence)
