"""Figure extractor: facts -> the person's numbers (income, household, savings, rent...).

One call per assessment round, shared by every grant, so the same 700 € is never compared
twice in two different ways. It only reads figures; asesor.checks compares them with the
norm's limits. Each figure must cite the facts it comes from, or it is dropped.
"""

from __future__ import annotations

import json

from pydantic import BaseModel

from asesor.checks import QUANTITIES, Quantity
from asesor.contracts import FactSheet
from asesor.llm import LLM

SYSTEM = """Lees los HECHOS que ha contado una persona (cada uno con un id) y sacas de ellos unas
cantidades concretas. Para cada cantidad que se te pide:
- "valor": el número (o true/false) si los hechos lo dicen o se deduce sin suponer nada
  (por ejemplo, si vive sola los ingresos de su hogar son los suyos; "gana 1.400 al mes" = 1400).
- "menos_de" / "mas_de": si solo se sabe una cota ("menos de 23.700 €" -> menos_de 23700).
- No hace falta la cifra exacta: si dice una aproximada ("unos 700", "poco más de 1.000",
  "cobro el mínimo"), pon ese número como valor, o una cota si es lo que dice ("menos de...").
  Mejor un número aproximado que null.
- null solo si los hechos no dan ninguna pista. Nunca inventes una cifra que no se deduzca.
Cifras al mes en euros salvo que la cantidad diga otra cosa; si la persona da una cifra al año,
divídela entre 12. Cita en fact_ids los ids de los hechos de los que sale cada cantidad.
Responde SOLO con JSON: {"cantidades": [{"nombre": "...", "valor": ... | null,
"menos_de": ... | null, "mas_de": ... | null, "fact_ids": ["f1"]}]}"""


class _Item(BaseModel):
    nombre: str
    valor: float | bool | None = None
    menos_de: float | None = None
    mas_de: float | None = None
    fact_ids: list[str] = []


class _Reply(BaseModel):
    cantidades: list[_Item]


def extract(facts: FactSheet, names: set[str], llm: LLM | None) -> list[Quantity]:
    if llm is None or not facts.facts or not names:
        return []
    wanted = {n: QUANTITIES[n][0] for n in sorted(names) if n in QUANTITIES}
    user = {
        "hechos": [{"id": f.id, "texto": f.text} for f in facts.facts],
        "cantidades_pedidas": wanted,
    }
    try:
        reply = llm.chat_json(
            [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": json.dumps(user, ensure_ascii=False)},
            ],
            _Reply,
            max_tokens=800,
        )
    except Exception:  # noqa: BLE001 - no figures: the checked requirements stay unknown
        return []
    return [
        Quantity(name=i.nombre, value=i.valor, below=i.menos_de, above=i.mas_de, fact_ids=i.fact_ids)
        for i in reply.cantidades
        if i.nombre in wanted
    ]
