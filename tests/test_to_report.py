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


def test_e3_rows_come_from_the_rewrite_summary(tmp_path):
    md = tmp_path / "rag_rewrite.md"
    assert "?" in to_report.e3_tex(md)
    md.write_text(
        "# x\n\n| consulta | a | b |\n|---|---|---|\n| original | 25 % | 0.20 |\n"
        "| original + qwen | 81 % | 0.66 |\n",
        encoding="utf-8",
    )
    tex = to_report.e3_tex(md)
    assert r"Original & 25\,\% & 0,20\\" in tex and r"Orig.\,+\,Qwen & 81" in tex


def test_thinking_compares_the_same_personas(tmp_path):
    p = personas()[0]
    base, think = tmp_path / "noche.jsonl", tmp_path / "pensando.jsonl"
    assert "sin medir" in to_report.thinking_tex({}, to_report.groups(think))
    row = run_persona(p, "multi", 0, "t", "stub", "abc")
    base.write_text(row.model_dump_json() + "\n", encoding="utf-8")
    slow = row.model_copy(update={"seconds": row.seconds * 3 + 3, "tokens_out": row.tokens_out + 1})
    think.write_text(slow.model_dump_json() + "\n", encoding="utf-8")
    tex = to_report.thinking_tex(to_report.groups(base), to_report.groups(think))
    assert "1 personas" in tex and "times" in tex
