"""Pre-flight check of the central LLM before a long run. Exit code 0 = ready.

    uv run python deploy/check_llm.py

1. ASESOR_LLM_BASE_URL is set and /models answers; the configured model is listed.
2. A tiny chat completion works with the parameters the agents use (no thinking, JSON mode).
3. One real assessment of a card returns valid marks.
"""

from __future__ import annotations

import sys
import time

import httpx

from asesor.agents.evaluator import assess_grant
from asesor.contracts import Fact, FactSheet
from asesor.grants import load_grants
from asesor.llm import LLM, extract_json, load_dotenv


def fail(msg: str) -> None:
    print(f"FALLO: {msg}")
    sys.exit(1)


def main() -> None:
    load_dotenv()
    llm = LLM()
    if not llm.base_url:
        fail("ASESOR_LLM_BASE_URL no está definida. Cópiala del documento guía de la GPU a .env")
    print(f"endpoint: {llm.base_url}  modelo: {llm.model}")
    try:
        r = httpx.get(
            f"{llm.base_url.rstrip('/')}/models",
            headers={"Authorization": f"Bearer {llm.api_key}"},
            timeout=10,
        )
        r.raise_for_status()
    except httpx.HTTPError as e:
        fail(f"/models no responde ({e}). ¿Estás dentro de una sesión de la DGX?")
    ids = [m.get("id") for m in r.json().get("data", [])]
    print(f"modelos servidos: {ids}")
    if llm.model not in ids:
        fail(f"el modelo {llm.model!r} no está en la lista; pon ASESOR_LLM_MODEL a uno de {ids}")

    t0 = time.perf_counter()
    try:
        reply = llm.chat(
            [{"role": "user", "content": 'Responde solo con JSON: {"ok": true}'}],
            temperature=0,
            max_tokens=20,
            response_format={"type": "json_object"},
        )
        assert extract_json(reply).get("ok") is True, reply
    except Exception as e:  # noqa: BLE001
        fail(f"chat JSON: {e}. Prueba ASESOR_LLM_THINKING=1 si el servidor rechaza chat_template_kwargs")
    print(f"chat JSON ok ({time.perf_counter() - t0:.1f}s)")

    grants = load_grants(only_reviewed=False)
    g = next(g for g in grants if g.id == "es-sepe-prestacion-desempleo")
    facts = FactSheet(
        municipality="Madrid",
        facts=[
            Fact(id="f1", text="Me despidieron hace dos semanas", origin="citizen"),
            Fact(id="f2", text="Tengo 41 años", origin="citizen"),
            Fact(id="f3", text="No me he apuntado al paro todavía", origin="citizen"),
        ],
    )
    t0 = time.perf_counter()
    a = assess_grant(facts, g, llm)
    marks = {m.requirement_id: m.mark for m in a.marks}
    print(f"evaluación de prueba ({time.perf_counter() - t0:.1f}s): {marks}")
    if not marks or all(m == "unknown" for m in marks.values()):
        fail("el evaluador solo devuelve unknown: revisa el log del modelo")
    print(f"uso: {llm.meter.usage}")
    print("LISTO")


if __name__ == "__main__":
    main()
