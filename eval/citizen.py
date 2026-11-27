"""Simulated citizen for the evaluation (W5).

An LLM plays the persona: it answers each interview question from the hidden profile, in the
persona's register, and says "No sé" for anything the persona does not know (`knows` false).
The citizen never sees the cards or the gold labels.
"""

from __future__ import annotations

import copy
import json

from asesor.contracts import Persona
from asesor.llm import LLM, extract_json

REGISTER_STYLE = {
    "colloquial": "Hablas de forma coloquial, frases cortas, sin tecnicismos, a veces sin tildes.",
    "low_literacy": "Escribes con faltas de ortografía, frases muy simples, no entiendes palabras técnicas.",
    "non_native": "Tu español no es nativo: frases simples, algún error de gramática.",
}

SYSTEM = """Interpretas a una persona real que habla con un asesor de ayudas públicas. {style}
Contesta SOLO a lo que te preguntan, en 1-2 frases, en primera persona, con los datos de tu
PERFIL. No des datos que no te pregunten. Si te preguntan algo que no está en tu perfil o que
el perfil marca como desconocido, responde "No sé" (puedes añadir algo breve como "ni idea").
No menciones que eres una IA ni el perfil. Responde SOLO con JSON: {{"answer": "..."}}"""


def visible_profile(persona: Persona) -> dict:
    """Hidden profile minus the fields the persona does not know, and minus eval metadata."""
    prof = copy.deepcopy(persona.hidden_profile)
    prof.pop("archetype", None)
    for path, known in persona.knows.items():
        if known:
            continue
        node = prof
        *parents, leaf = path.split(".")
        for p in parents:
            node = node.get(p, {}) if isinstance(node, dict) else {}
        if isinstance(node, dict):
            node.pop(leaf, None)
    return prof


class SimulatedCitizen:
    def __init__(self, persona: Persona, llm: LLM | None):
        self.persona = persona
        self.llm = llm
        self.profile = visible_profile(persona)

    def answer(self, question: str, options: list[str]) -> str:
        if self.llm is None:
            return "No sé"
        user = {
            "perfil": self.profile,
            "lo_que_ya_contaste_al_principio": self.persona.narrative,
            "pregunta_del_asesor": question,
            "opciones_sugeridas": options,
        }
        try:
            reply = self.llm.chat(
                [
                    {
                        "role": "system",
                        "content": SYSTEM.format(style=REGISTER_STYLE[self.persona.register_]),
                    },
                    {"role": "user", "content": json.dumps(user, ensure_ascii=False)},
                ],
                temperature=0.3,
                max_tokens=150,
                response_format={"type": "json_object"},
            )
            return str(extract_json(reply).get("answer") or "No sé")
        except Exception:  # noqa: BLE001 - a broken answer should not stop the run
            return "No sé"
