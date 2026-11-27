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


def summarise(rows: list[ResultRow], personas_dir: Path | None = None) -> str:
    gold_marks: dict[str, dict] = {}
    if personas_dir:
        for p in personas_dir.glob("p*.json"):
            d = json.loads(p.read_text(encoding="utf-8"))
            gold_marks[d["id"]] = d.get("gold_marks", {})
    groups: dict[tuple[str, int], list[ResultRow]] = defaultdict(list)
    for r in rows:
        groups[(r.arch, r.budget)].append(r)

    lines = [
        "| arch | budget | personas | acierto sección | prec. puedes | recall puedes | acierto marcas "
        "| preguntas | llamadas | tokens | segundos | errores |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for (arch, budget), rs in sorted(groups.items()):
        pairs = hit = tp = fp = fn = m_hit = m_tot = 0
        for r in rs:
            for g, s in r.gold.items():
                p = r.pred.get(g, "no_aplica")
                pairs += 1
                hit += p == s
                tp += p == "puedes" and s == "puedes"
                fp += p == "puedes" and s != "puedes"
                fn += p != "puedes" and s == "puedes"
            for g, marks in r.pred_marks.items():
                for req, m in marks.items():
                    gm = gold_marks.get(r.persona_id, {}).get(g, {}).get(req)
                    if gm is not None:
                        m_tot += 1
                        m_hit += m == gm
        n = len(rs)

        def pct(a: int, b: int) -> str:
            return f"{100 * a / b:.0f} %" if b else "—"

        lines.append(
            f"| {arch} | {budget} | {n} | {pct(hit, pairs)} | {pct(tp, tp + fp)} | {pct(tp, tp + fn)} "
            f"| {pct(m_hit, m_tot)} | {sum(r.questions_asked for r in rs) / n:.1f} "
            f"| {sum(r.llm_calls for r in rs) / n:.1f} "
            f"| {sum(r.tokens_in + r.tokens_out for r in rs) / n:,.0f} "
            f"| {sum(r.seconds for r in rs) / n:.0f} | {sum(bool(r.errors) for r in rs)} |"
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
