"""Numeric requirements decided by code (asesor.checks), not by the model."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from asesor import checks
from asesor.agents.extractor import extract
from asesor.checks import Quantity
from asesor.contracts import Check, Comparison, Fact, FactSheet, GrantAssessment, Persona, RequirementMark
from asesor.grants import load_grants
from asesor.llm import FakeLLM

PERSONAS_DIR = Path(__file__).resolve().parent.parent / "data" / "personas"


def load_personas() -> list[Persona]:
    return [
        Persona.model_validate(json.loads(p.read_text(encoding="utf-8")))
        for p in sorted(PERSONAS_DIR.glob("p*.json"))
    ]


GRANTS = {g.id: g for g in load_grants(only_reviewed=False)}
GRANTS_EVAL = {g.id: g for g in load_grants(only_reviewed=False, eval_fields=True)}
IMV = GRANTS["es-inss-ingreso-minimo-vital"]
SHEET = FactSheet(
    facts=[
        Fact(id="f1", text="Gana unos 700 € al mes de camarero", origin="citizen"),
        Fact(id="f2", text="Comparte piso con tres personas que no son familia", origin="citizen"),
    ]
)


def q(**figures) -> dict[str, Quantity]:
    out = {}
    for name, v in figures.items():
        out[name] = v if isinstance(v, Quantity) else Quantity(name=name, value=v, fact_ids=["f1"])
    return out


def imv_marks(model_mark: str, figures: dict) -> dict[str, RequirementMark]:
    a = GrantAssessment(
        grant_id=IMV.id,
        marks=[
            RequirementMark(requirement_id=r.id, mark=model_mark, fact_ids=["f1"], explanation="del modelo")
            for r in IMV.requirements
        ],
    )
    return {m.requirement_id: m for m in checks.apply(IMV, a, figures).marks}


def test_the_reviewers_case_is_decided_by_code_with_the_2026_limit():
    # 700 €/month, alone: the 2026 limit is 733,60 - 10 = 723,60 €, so code says yes,
    # whatever the model said, and the explanation carries the real numbers.
    m = imv_marks("no", q(household_monthly_eur=700, adults=1, minors=0))["vulnerabilidad_ingresos"]
    assert m.mark == "yes"
    assert "700 € al mes" in m.explanation and "724 € al mes" in m.explanation
    assert m.explanation != "del modelo" and m.fact_ids == ["f1"]


def test_code_overrules_a_model_that_moves_the_limit():
    m = imv_marks("yes", q(household_monthly_eur=800, adults=1, minors=0))["vulnerabilidad_ingresos"]
    assert m.mark == "no" and "llegan o pasan del límite" in m.explanation


def test_without_figures_a_models_no_stands_but_never_a_yes():
    """Review of 29/11: «no tiene trabajo» became a ✓ on income with no figure at all."""
    m = imv_marks("yes", q(adults=1, minors=0))["vulnerabilidad_ingresos"]  # income unknown
    assert m.mark == "unknown" and "los ingresos de tu hogar" in m.explanation and not m.fact_ids
    m = imv_marks("no", q(adults=1, minors=0))["vulnerabilidad_ingresos"]
    assert m.mark == "no" and m.explanation == "del modelo"


def test_requirements_without_a_check_keep_the_models_mark():
    marks = imv_marks("no", q(household_monthly_eur=500, adults=1, minors=0))
    assert marks["residencia_un_ano"].mark == "no" and marks["residencia_un_ano"].explanation == "del modelo"


def test_a_bound_decides_when_it_is_enough():
    c = Comparison(value="wealth_eur", op="<", limit="26409.60", label="tus ahorros", unit="€")
    below = {"wealth_eur": Quantity(name="wealth_eur", below=23700, fact_ids=["f1"])}
    above = {"wealth_eur": Quantity(name="wealth_eur", above=30000, fact_ids=["f1"])}
    vague = {"wealth_eur": Quantity(name="wealth_eur", below=40000, fact_ids=["f1"])}
    assert checks.compare(c, below).mark == "yes" and "menos de 23.700" in checks.compare(c, below).sentence
    assert checks.compare(c, above).mark == "no"
    assert checks.compare(c, vague).mark == "unknown"


def test_any_and_all_use_three_valued_logic():
    low = Comparison(value="own_monthly_eur", op="<=", limit="915.75", label="tus ingresos")
    imv = Comparison(value="receives_imv", op="==", limit="True", label="cobrar el IMV")
    any_ = Check(any=[low, imv])
    assert checks.decide(any_, q(receives_imv=True)).mark == "yes"  # one route is enough
    assert checks.decide(any_, q(own_monthly_eur=2000)).mark == "unknown"  # the other route is open
    assert checks.decide(any_, q(own_monthly_eur=2000, receives_imv=False)).mark == "no"
    all_ = Check(all=[low, imv])
    assert checks.decide(all_, q(own_monthly_eur=2000)).mark == "no"
    assert checks.decide(all_, q(own_monthly_eur=500)).mark == "unknown"


def test_a_partial_check_cannot_reject():
    comedor = GRANTS["cam-becas-comedor-escolar"]
    req = next(r for r in comedor.requirements if r.check)
    assert req.check.can_reject is False
    a = GrantAssessment(
        grant_id=comedor.id,
        marks=[
            RequirementMark(
                requirement_id=req.id, mark="yes", fact_ids=["f1"], explanation="víctima de violencia"
            )
        ],
    )
    out = checks.apply(comedor, a, q(household_monthly_eur=4000, adults=2, minors=1, receives_imv=False))
    # The checked routes fail and others are not modelled: neither the model's ✓ nor a ✗, but «?».
    assert out.marks[0].mark == "unknown" and "otra vía" in out.marks[0].explanation
    a_no = a.model_copy(update={"marks": [a.marks[0].model_copy(update={"mark": "no"})]})
    assert (
        checks.apply(comedor, a_no, q(household_monthly_eur=4000, adults=2, minors=1, receives_imv=False))
        .marks[0]
        .mark
        == "no"
    )


def test_bono_social_with_a_two_person_household_is_not_a_yes():
    """Review of 29/11, case 4: 2.300 €/month for two adults with a disability got a ✓."""
    bono = GRANTS["es-bono-social-electrico"]
    req = next(r for r in bono.requirements if r.check)
    a = GrantAssessment(
        grant_id=bono.id,
        marks=[
            RequirementMark(
                requirement_id=req.id, mark="yes", fact_ids=["f1"], explanation="por debajo de 12.600 €"
            )
        ],
    )
    figures = q(
        household_monthly_eur=2300,
        adults=2,
        minors=0,
        special_situation=True,
        large_family=False,
        receives_imv=False,
    )
    m = checks.apply(bono, a, figures).marks[0]
    assert m.mark == "unknown"  # limit 700 × (1,5 + 0,3 + 1) = 1.960 €/month < 2.300 €
    assert "1.960" in m.explanation and "2.300" in m.explanation


def test_figures_need_a_fact_the_person_gave():
    found = [
        Quantity(name="own_monthly_eur", value=700, fact_ids=["f1"]),
        Quantity(name="adults", value=1, fact_ids=["f99"]),  # invented fact id
        Quantity(name="inventada", value=1, fact_ids=["f1"]),  # not in the vocabulary
    ]
    assert set(checks.usable(found, SHEET)) == {"own_monthly_eur"}


def test_check_expressions_cannot_call_anything_but_min_and_max():
    with pytest.raises(ValueError):
        checks._eval("__import__('os')", {})
    with pytest.raises(ValueError):
        checks._eval("(1).__class__", {})


def _figures_from_profile(p: dict) -> dict[str, Quantity]:
    inc, hh, h, w, b = p["income"], p["household"], p["housing"], p["wealth"], p["benefits"]
    special = p["health"]["disability_pct"] >= 33 or hh.get("child_disability") or hh.get("single_parent")
    vals = {
        "own_monthly_eur": inc["own_monthly_eur"],
        "household_monthly_eur": inc["household_monthly_eur"],
        "adults": hh["adults"],
        "minors": hh["minors"],
        "wealth_eur": w["net_eur"],
        "rent_eur": h["rent_eur"],
        "room": h.get("room", False),
        "has_regular_income": inc.get("has_regular_income"),
        "receives_imv": b["imv"],
        "large_family": hh.get("large_family"),
        "special_situation": bool(special),
    }
    return {k: Quantity(name=k, value=v, fact_ids=["f1"]) for k, v in vals.items() if v is not None}


def test_every_check_agrees_with_the_evaluation_oracle_on_full_profiles():
    """The check (system) and the oracle (evaluation) copy the same limits from the norm."""
    from eval.oracle import gold_marks

    compared = 0
    for persona in load_personas():
        figures = _figures_from_profile(persona.hidden_profile)
        for gid, grant in GRANTS_EVAL.items():
            gold = gold_marks(grant, persona, full_information=True)
            for r in grant.requirements:
                if not r.check:
                    continue
                got = checks.decide(r.check, figures).mark
                if got == "unknown" or gold[r.id] == "unknown":
                    continue
                if r.check.can_reject or got == "yes":
                    assert got == gold[r.id], (persona.id, gid, r.id, got, gold[r.id])
                    compared += 1
    assert compared > 100


def test_session_reads_figures_once_and_code_decides(monkeypatch):
    from asesor.agents.session import Session

    monkeypatch.setenv("ASESOR_NUMERIC_CHECK", "1")
    calls = {"extract": 0}

    def reply(messages):
        system = messages[0]["content"]
        if "cantidades" in system:
            calls["extract"] += 1
            return json.dumps(
                {
                    "cantidades": [
                        {"nombre": "household_monthly_eur", "valor": 800, "fact_ids": ["f1"]},
                        {"nombre": "adults", "valor": 1, "fact_ids": ["f2"]},
                        {"nombre": "minors", "valor": 0, "fact_ids": ["f2"]},
                    ]
                }
            )
        # Every assessor says "yes" to everything, citing f1: code must still say no to 800 €.
        ids = [r["requirement_id"] for r in json.loads(messages[1]["content"])["ayuda"]["requisitos"]]
        return json.dumps(
            {
                "marks": [
                    {"requirement_id": i, "mark": "yes", "fact_ids": ["f1"], "explanation": "sí"} for i in ids
                ]
            }
        )

    s = Session(arch="multi", budget=0, grants=[IMV], llm=FakeLLM(reply=reply))
    s.sheet = SHEET
    a = s._run_assessors([IMV])[0]
    marks = {m.requirement_id: m.mark for m in a.marks}
    assert marks["vulnerabilidad_ingresos"] == "no" and marks["residencia_un_ano"] == "yes"
    s._run_assessors([IMV])
    assert calls["extract"] == 1  # same facts: figures are cached

    monkeypatch.setenv("ASESOR_NUMERIC_CHECK", "0")
    s2 = Session(arch="multi", budget=0, grants=[IMV], llm=FakeLLM(reply=reply))
    s2.sheet = SHEET
    off = {m.requirement_id: m.mark for m in s2._run_assessors([IMV])[0].marks}
    assert off["vulnerabilidad_ingresos"] == "yes"  # ablation: the model's mark stands


def test_extractor_keeps_only_requested_figures():
    llm = FakeLLM(
        reply=lambda m: json.dumps(
            {
                "cantidades": [
                    {"nombre": "own_monthly_eur", "valor": 700, "fact_ids": ["f1"]},
                    {"nombre": "rent_eur", "valor": 450, "fact_ids": ["f1"]},
                ]
            }
        )
    )
    got = extract(SHEET, {"own_monthly_eur"}, llm)
    assert [x.name for x in got] == ["own_monthly_eur"]


def test_unknown_household_size_can_confirm_but_never_reject():
    """Limits grow with the household: passing with the smallest one is passing for sure."""
    m = imv_marks("no", q(household_monthly_eur=500, adults=1))["vulnerabilidad_ingresos"]
    assert m.mark == "yes" and "hogar de una persona" in m.explanation
    assert checks.decide(IMV.requirements[2].check, q(household_monthly_eur=800, adults=1)).mark == "unknown"
    # with two children the limit would be higher: code gives no "no" without the size
    per_person = Comparison(
        value="household_monthly_eur * 12 / (adults + minors)",
        op="<",
        limit="8400",
        label="la renta por persona",
    )
    assert checks.compare(per_person, q(household_monthly_eur=600)).mark == "yes"  # 7.200 €/year even alone
    assert checks.compare(per_person, q(household_monthly_eur=900)).mark == "unknown"


def test_explanations_agree_in_number():
    plural = Comparison(
        value="household_monthly_eur", op="<", limit="700", label="los ingresos de tu hogar", unit="€ al mes"
    )
    singular = Comparison(value="rent_eur", op="<=", limit="600", label="tu alquiler", unit="€ al mes")
    assert (
        "Los ingresos de tu hogar (500 € al mes) están por debajo"
        in checks.compare(plural, q(household_monthly_eur=500)).sentence
    )
    assert "llegan o pasan del límite" in checks.compare(plural, q(household_monthly_eur=900)).sentence
    assert "Tu alquiler (650 € al mes) pasa del límite" in checks.compare(singular, q(rent_eur=650)).sentence
