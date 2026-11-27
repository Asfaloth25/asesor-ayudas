"""Interfaces 8-9: personas, label oracle and results rows."""

from __future__ import annotations

import json
from pathlib import Path

from asesor.contracts import Persona
from asesor.grants import load_grants
from eval.oracle import gold_marks, gold_section
from eval.run_eval import run_persona

PERSONAS = Path(__file__).resolve().parents[2] / "data" / "personas"


def personas() -> list[Persona]:
    return [
        Persona.model_validate(json.loads(p.read_text(encoding="utf-8")))
        for p in sorted(PERSONAS.glob("*.json"))
    ]


def test_personas_validate():
    assert personas()


def test_persona_gold_matches_oracle():
    """Hand-written gold labels must agree with the cards' oracle predicates."""
    grants = {g.id: g for g in load_grants(only_reviewed=False, eval_fields=True)}
    for p in personas():
        for grant_id, section in p.gold.items():
            g = grants[grant_id]
            assert gold_section(g, p) == section, (p.id, grant_id)
            assert gold_marks(g, p) == p.gold_marks[grant_id], (p.id, grant_id)


def test_missing_profile_field_is_unknown():
    g = next(
        g for g in load_grants(only_reviewed=False, eval_fields=True) if g.id == "es-sepe-subsidio-desempleo"
    )
    p = Persona(id="x", register="colloquial", narrative="", hidden_profile={})
    assert set(gold_marks(g, p).values()) == {"unknown"}


def test_run_persona_produces_result_row():
    row = run_persona(personas()[0], "multi", 2, "test", "stub", "abc")
    assert row.persona_id == personas()[0].id
    assert row.questions_asked <= 2
    assert not row.errors
