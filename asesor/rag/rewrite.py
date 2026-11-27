"""Query rewriting for retrieval (W2): citizen's words -> Spanish legal terms.

"me echaron del curro" shares no words with the LGSS ("situación legal de desempleo",
"despido"), and a small embedding model does not bridge slang either. The LLM rewrites the
query in the vocabulary of the law; retrieval then fuses the original and the rewrite
(`retrieve_multi`), so a bad rewrite cannot lose what the original already found.
"""

from __future__ import annotations

import json

from pydantic import BaseModel

from asesor.llm import LLM

SYSTEM = """Reescribes consultas para buscar en legislación española (BOE) sobre ayudas y
prestaciones públicas. Recibes lo que dice una persona, con sus palabras, y la ayuda de la que
se trata. Devuelve una consulta breve (una o dos frases, sin adornos) con los términos jurídicos
que usaría la norma para esa situación: por ejemplo "despido" -> "situación legal de desempleo,
extinción del contrato"; "dinero que me dan" -> "cuantía de la ayuda". No respondas a la
pregunta ni inventes cifras ni artículos. Responde SOLO con JSON: {"consulta": "..."}"""


class _Rewrite(BaseModel):
    consulta: str


def rewrite_query(text: str, llm: LLM | None, grant_name: str | None = None) -> str | None:
    """Legal-terms rewrite of `text`, or None (no LLM, or the call failed)."""
    if llm is None or not text.strip():
        return None
    user = {"lo_que_dice_la_persona": text, "ayuda": grant_name}
    try:
        out = llm.chat_json(
            [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": json.dumps(user, ensure_ascii=False)},
            ],
            _Rewrite,
            max_tokens=120,
        )
    except Exception:  # noqa: BLE001 - retrieval falls back to the original query
        return None
    return out.consulta.strip() or None
