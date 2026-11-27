"""W8: gold that respects what the persona knows, result rows for failure analysis, metrics."""

from __future__ import annotations

from asesor.contracts import Persona, ResultRow
from asesor.grants import load_grants
from eval.analyze import summarise
from eval.oracle import gold_marks, gold_section

GRANTS = {g.id: g for g in load_grants(only_reviewed=False, eval_fields=True)}
IMV = GRANTS["es-inss-ingreso-minimo-vital"]


def imv_persona(knows_wealth: bool) -> Persona:
    return Persona(
        id="x", register="colloquial", narrative="",
        hidden_profile={
            "age": 40, "residence": {"legal_years": 10},
            "household": {"adults": 1, "minors": 0},
            "income": {"household_monthly_eur": 0},
            "wealth": {"net_eur": 0},
            "employment": {"company_director": False},
        },
        knows={"wealth.net_eur": knows_wealth},
    )  # fmt: skip


def test_a_field_the_persona_does_not_know_makes_the_gold_podrias():
    assert gold_section(IMV, imv_persona(knows_wealth=True)) == "puedes"
    p = imv_persona(knows_wealth=False)
    assert gold_marks(IMV, p)["patrimonio"] == "unknown"
    assert gold_section(IMV, p) == "podrias"
    assert gold_section(IMV, p, full_information=True) == "puedes"


def test_every_oracle_evaluates_on_every_persona_with_full_information():
    """A typo in a predicate or a field the generator forgot would silently give `unknown`."""
    import json
    from pathlib import Path

    personas = [
        Persona.model_validate(json.loads(p.read_text(encoding="utf-8")))
        for p in sorted((Path(__file__).resolve().parents[1] / "data" / "personas").glob("p*.json"))
    ]
    for g in GRANTS.values():
        for r in g.requirements:
            assert r.oracle, (g.id, r.id)
        for p in personas:
            marks = gold_marks(g, p, full_information=True)
            assert "unknown" not in marks.values(), (g.id, p.id, marks)


def row(pred: dict, gold: dict, **kw) -> ResultRow:
    base = dict(
        run="t", persona_id="p", arch="multi", budget=10, model="m", commit="c", pred=pred, gold=gold,
        pred_marks={}, questions_asked=2, tokens_in=10, tokens_out=5, llm_calls=3, seconds=1.0,
    )  # fmt: skip
    return ResultRow(**{**base, **kw})


def test_summary_has_the_trivial_baseline_macro_f1_casi_recall_and_false_puedes():
    gold = {"a": "puedes", "b": "casi", "c": "no_aplica", "d": "podrias"}
    pred = {"a": "puedes", "b": "casi", "d": "puedes"}  # c hidden = no_aplica; d is a false "puedes"
    md = summarise([row(pred, gold)])
    lines = md.splitlines()
    header = [h.strip() for h in lines[0].strip("|").split("|")]
    for col in ("macro-F1", "recall casi", "falsos puedes"):
        assert col in header
    multi = dict(zip(header, (c.strip() for c in lines[2].strip("|").split("|")), strict=True))
    assert multi["acierto sección"] == "75 %"
    assert multi["recall casi"] == "100 %"
    assert multi["falsos puedes"] == "1"
    trivial = next(line for line in lines if "siempre no_aplica" in line)
    assert "25 %" in trivial  # one of four sections is no_aplica


def test_result_rows_without_the_new_fields_still_load():
    old = row({}, {}).model_dump()
    for k in ("transcript", "facts", "explanations"):
        old.pop(k)
    assert ResultRow.model_validate(old).transcript == []
