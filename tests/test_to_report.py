"""eval.to_report: results -> report rows and landing, also before any result exists."""

from __future__ import annotations

from eval import to_report
from eval.run_eval import run_persona
from tests.contracts.test_personas_oracle import personas


def test_without_results_everything_is_a_placeholder(tmp_path):
    g = to_report.groups(tmp_path / "noche.jsonl")
    tex = to_report.e1e2_tex(g)
    assert tex.count("\\\\") == 7 and "?" in tex
    assert "todavía no ha terminado" in to_report.landing_md(g, tmp_path / "rag_rewrite.md")


def test_with_results_rows_carry_numbers(tmp_path):
    p = personas()[0]
    path = tmp_path / "noche.jsonl"
    path.write_text(
        "\n".join(
            run_persona(p, a, b, "t", "stub", "abc").model_dump_json()
            for a in ("multi", "single")
            for b in (0, 10)
        )
        + "\n",
        encoding="utf-8",
    )
    g = to_report.groups(path)
    tex = to_report.e1e2_tex(g)
    assert "B, 10 preg. & " in tex and "B, 10 preg. & ? " not in tex
    (tmp_path / "rag_rewrite.md").write_text(
        "# x\n\n| consulta | a |\n|---|---|\n| original | 1 |\n\n## y\n| z |\n"
    )
    md = to_report.landing_md(g, tmp_path / "rag_rewrite.md")
    assert "| B, hasta 10 preguntas |" in md and "| original | 1 |" in md and "| z |" not in md
