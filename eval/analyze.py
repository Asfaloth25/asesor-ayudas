"""Summarise results/<run>.jsonl into a Markdown table (W8 -> W9).

    uv run python -m eval.analyze results/noche.jsonl [--out results/noche.md]

Per configuration (arch, budget):
- section accuracy over every (persona, grant) pair; a grant missing from `pred` was hidden
  by the report, i.e. predicted `no_aplica`;
- precision and recall of "puedes" (the claim that matters most to a citizen);
- mark accuracy over requirements of grants shown in the report;
- mean questions, LLM calls, tokens and seconds per persona; rows with errors.
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

from asesor.contracts import ResultRow
from asesor.grants import load_grants

SECTIONS = ("puedes", "podrias", "casi", "no_aplica")


def _pct(a: int, b: int) -> str:
    return f"{100 * a / b:.0f} %" if b else "—"


def _macro_f1(pairs: list[tuple[str, str]]) -> float:
    """Mean F1 over the four sections that appear in gold or prediction."""
    f1s = []
    for s in SECTIONS:
        tp = sum(p == s and g == s for p, g in pairs)
        fp = sum(p == s and g != s for p, g in pairs)
        fn = sum(p != s and g == s for p, g in pairs)
        if tp + fp + fn:
            f1s.append(2 * tp / (2 * tp + fp + fn))
    return sum(f1s) / len(f1s) if f1s else 0.0


def config_metrics(rs: list[ResultRow]) -> dict:
    """Numbers of one configuration, for the report and the landing (eval.to_report)."""
    pairs = [(r.pred.get(g, "no_aplica"), s) for r in rs for g, s in r.gold.items()]
    tp = sum(p == "puedes" and s == "puedes" for p, s in pairs)
    fp = sum(p == "puedes" and s != "puedes" for p, s in pairs)
    fn = sum(p != "puedes" and s == "puedes" for p, s in pairs)
    casi_tot = sum(s == "casi" for _, s in pairs)
    n = len(rs) or 1
    return {
        "personas": len(rs),
        "acc": sum(p == s for p, s in pairs) / len(pairs) if pairs else None,
        "f1": _macro_f1(pairs),
        "prec_puedes": tp / (tp + fp) if tp + fp else None,
        "rec_puedes": tp / (tp + fn) if tp + fn else None,
        "false_puedes": fp,
        "rec_casi": sum(p == "casi" and s == "casi" for p, s in pairs) / casi_tot if casi_tot else None,
        "questions": sum(r.questions_asked for r in rs) / n,
        "calls": sum(r.llm_calls for r in rs) / n,
        "tokens": sum(r.tokens_in + r.tokens_out for r in rs) / n,
        "seconds": sum(r.seconds for r in rs) / n,
        "errors": sum(bool(r.errors) for r in rs),
    }


def trivial_metrics(rs: list[ResultRow]) -> dict:
    pairs = [("no_aplica", s) for r in rs for s in r.gold.values()]
    return {
        "acc": sum(s == "no_aplica" for _, s in pairs) / len(pairs) if pairs else None,
        "f1": _macro_f1(pairs),
    }


def load_rows(path: Path) -> list[ResultRow]:
    """Rows of a results file, keeping the last one per configuration (resumed runs)."""
    rows = [
        ResultRow.model_validate_json(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()
    ]
    return list({(r.persona_id, r.arch, r.budget): r for r in rows}.values())


def summarise(rows: list[ResultRow], personas_dir: Path | None = None) -> str:
    """One row per (arch, budget) plus the trivial baseline "siempre no_aplica".

    A grant missing from `pred` was hidden by the report, i.e. predicted `no_aplica`.
    "falsos puedes" counts (persona, grant) pairs shown as "Puedes solicitar" whose gold is not.
    """
    gold_marks: dict[str, dict] = {}
    if personas_dir:
        for p in personas_dir.glob("p*.json"):
            d = json.loads(p.read_text(encoding="utf-8"))
            gold_marks[d["id"]] = d.get("gold_marks", {})
    groups: dict[tuple[str, int], list[ResultRow]] = defaultdict(list)
    for r in rows:
        groups[(r.arch, r.budget)].append(r)

    lines = [
        "| arch | budget | personas | acierto sección | macro-F1 | prec. puedes | recall puedes "
        "| falsos puedes | recall casi | acierto marcas | preguntas | llamadas | tokens | segundos "
        "| errores |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for (arch, budget), rs in sorted(groups.items()):
        pairs = [(r.pred.get(g, "no_aplica"), s) for r in rs for g, s in r.gold.items()]
        hit = sum(p == s for p, s in pairs)
        tp = sum(p == "puedes" and s == "puedes" for p, s in pairs)
        fp = sum(p == "puedes" and s != "puedes" for p, s in pairs)
        fn = sum(p != "puedes" and s == "puedes" for p, s in pairs)
        casi_hit = sum(p == "casi" and s == "casi" for p, s in pairs)
        casi_tot = sum(s == "casi" for _, s in pairs)
        m_hit = m_tot = 0
        for r in rs:
            for g, marks in r.pred_marks.items():
                for req, m in marks.items():
                    gm = gold_marks.get(r.persona_id, {}).get(g, {}).get(req)
                    if gm is not None:
                        m_tot += 1
                        m_hit += m == gm
        n = len(rs)
        lines.append(
            f"| {arch} | {budget} | {n} | {_pct(hit, len(pairs))} | {_macro_f1(pairs):.2f} "
            f"| {_pct(tp, tp + fp)} | {_pct(tp, tp + fn)} | {fp} | {_pct(casi_hit, casi_tot)} "
            f"| {_pct(m_hit, m_tot)} | {sum(r.questions_asked for r in rs) / n:.1f} "
            f"| {sum(r.llm_calls for r in rs) / n:.1f} "
            f"| {sum(r.tokens_in + r.tokens_out for r in rs) / n:,.0f} "
            f"| {sum(r.seconds for r in rs) / n:.0f} | {sum(bool(r.errors) for r in rs)} |"
        )
    # Trivial baseline over the gold of one configuration (every configuration shares the gold).
    if groups:
        rs = next(iter(sorted(groups.items())))[1]
        pairs = [("no_aplica", s) for r in rs for s in r.gold.values()]
        hit = sum(s == "no_aplica" for _, s in pairs)
        lines.append(
            f"| siempre no_aplica | — | {len(rs)} | {_pct(hit, len(pairs))} | {_macro_f1(pairs):.2f} "
            f"| — | 0 % | 0 | 0 % | — | 0 | 0 | 0 | 0 | 0 |"
        )
    return "\n".join(lines)


def per_grant(rows: list[ResultRow]) -> str:
    names = {g.id: g.name for g in load_grants(only_reviewed=False)}
    acc: dict[tuple[str, str], list[bool]] = defaultdict(list)
    for r in rows:
        for g, s in r.gold.items():
            acc[(g, r.arch)].append(r.pred.get(g, "no_aplica") == s)
    archs = sorted({r.arch for r in rows})
    lines = ["| ayuda | " + " | ".join(archs) + " |", "|---|" + "---|" * len(archs)]
    for g in sorted({k[0] for k in acc}):
        cells = []
        for a in archs:
            v = acc.get((g, a), [])
            cells.append(f"{100 * sum(v) / len(v):.0f} %" if v else "—")
        lines.append(f"| {names.get(g, g)} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("results", type=Path)
    ap.add_argument(
        "--personas", type=Path, default=Path(__file__).resolve().parent.parent / "data" / "personas"
    )
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    rows = [
        ResultRow.model_validate_json(line)
        for line in args.results.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    # Keep the last row per configuration (a resumed run may have retried failed ones).
    last = {(r.persona_id, r.arch, r.budget): r for r in rows}
    rows = list(last.values())
    md = (
        f"# Resultados: {args.results.stem}\n\n## Por configuración\n\n{summarise(rows, args.personas)}\n\n"
        f"## Acierto de sección por ayuda\n\n{per_grant(rows)}\n"
    )
    print(md)
    if args.out:
        args.out.write_text(md, encoding="utf-8")


if __name__ == "__main__":
    main()
