"""eval.failures: which sessions to analyse by hand."""

from __future__ import annotations

from asesor.contracts import Fact, FactSheet, ResultRow
from eval.failures import pick, render


def row(pid: str, pred: dict, gold: dict) -> ResultRow:
    return ResultRow(
        run="t", persona_id=pid, arch="multi", budget=10, model="m", commit="c", pred=pred, gold=gold,
        pred_marks={"g1": {"r1": "yes"}}, questions_asked=3, tokens_in=1, tokens_out=1, llm_calls=1,
        seconds=1.0, transcript=[{"role": "citizen", "text": "me echaron"}],
        facts=FactSheet(facts=[Fact(id="f1", text="Despedido", origin="citizen")]),
        explanations={"g1": {"r1": "Dijiste que te despidieron."}},
    )  # fmt: skip


def test_false_puedes_first_then_missed_casi_one_case_per_persona():
    rows = [
        row("p1", {"g1": "podrias"}, {"g1": "casi"}),  # missed casi
        row("p2", {"g1": "puedes"}, {"g1": "no_aplica"}),  # false puedes
        row("p2", {"g2": "puedes"}, {"g2": "podrias"}),  # same persona: skipped
        row("p3", {"g1": "puedes"}, {"g1": "puedes"}),  # right: never picked
    ]
    picked = pick(rows, 5)
    assert [(r.persona_id, k) for _, r, k in picked] == [("p2", "falso puedes"), ("p1", "casi no detectado")]


def test_render_shows_conversation_facts_and_marks_against_gold():
    g, r, k = pick([row("p2", {"g1": "puedes"}, {"g1": "no_aplica"})])[0]
    md = render(g, r, k, {"g1": {"r1": "no"}})
    assert "me echaron" in md and "`f1` Despedido" in md
    assert "| r1 | yes | no | Dijiste que te despidieron. |" in md
