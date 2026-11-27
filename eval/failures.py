"""Pick the sessions to analyse by hand from results/<run>.jsonl (W8 -> W9: "5 fallos").

    uv run python -m eval.failures results/noche.jsonl --arch multi --budget 10 [--n 5] [--out f.md]

Priority: false "puedes" (the costliest error), then missed "casi", then other wrong sections.
One case per persona, so the five cover different people. For each: the conversation, the fact
sheet the assessors judged, and every requirement of the grant with predicted vs gold mark and
the assessor's explanation, so the cause can be placed in the interview, the evidence or the
assessor.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from asesor.contracts import ResultRow

ROOT = Path(__file__).resolve().parent.parent
PRIORITY = ("falso puedes", "casi no detectado", "sección equivocada")


def kind(pred: str, gold: str) -> str | None:
    if pred == gold:
        return None
    if pred == "puedes":
        return "falso puedes"
    if gold == "casi":
        return "casi no detectado"
    return "sección equivocada"


def pick(rows: list[ResultRow], n: int = 5) -> list[tuple[str, ResultRow, str]]:
    cases = []
    for r in rows:
        for g, s in r.gold.items():
            k = kind(r.pred.get(g, "no_aplica"), s)
            if k:
                cases.append((PRIORITY.index(k), r.persona_id, g, k, r))
    cases.sort(key=lambda c: (c[0], c[1], c[2]))
    out, seen = [], set()
    for _, pid, g, k, r in cases:
        if pid in seen:
            continue
        seen.add(pid)
        out.append((g, r, k))
        if len(out) == n:
            break
    return out


def render(g: str, r: ResultRow, k: str, gold_marks: dict) -> str:
    lines = [
        f"## {r.persona_id} · {g} · {k}",
        "",
        f"Predicho **{r.pred.get(g, 'no_aplica')}**, oro **{r.gold[g]}** "
        f"({r.arch}, {r.budget} preguntas, {r.questions_asked} hechas).",
        "",
        "**Conversación**",
        "",
    ]
    lines += [f"- *{t.get('role')}*: {t.get('text')}" for t in r.transcript] or ["- (sin transcripción)"]
    lines += ["", "**Hechos que vieron los evaluadores**", ""]
    facts = r.facts.facts if r.facts else []
    lines += [f"- `{f.id}` {f.text}" for f in facts] or ["- (ninguno)"]
    lines += ["", "| requisito | predicho | oro | explicación del evaluador |", "|---|---|---|---|"]
    pm, gm, ex = r.pred_marks.get(g, {}), gold_marks.get(g, {}), r.explanations.get(g, {})
    for req in sorted(set(pm) | set(gm)):
        lines.append(f"| {req} | {pm.get(req, '—')} | {gm.get(req, '—')} | {ex.get(req, '')} |")
    lines += ["", "Causa (entrevista / evidencia / evaluador): _por rellenar_", ""]
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("results", type=Path)
    ap.add_argument("--arch", default="multi")
    ap.add_argument("--budget", type=int, default=10)
    ap.add_argument("--n", type=int, default=5)
    ap.add_argument("--personas", type=Path, default=ROOT / "data" / "personas")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    rows = [
        ResultRow.model_validate_json(x) for x in args.results.read_text(encoding="utf-8").splitlines() if x
    ]
    rows = [r for r in rows if r.arch == args.arch and r.budget == args.budget and not r.errors]
    gold = {
        json.loads(p.read_text(encoding="utf-8"))["id"]: json.loads(p.read_text(encoding="utf-8"))[
            "gold_marks"
        ]
        for p in args.personas.glob("p*.json")
    }
    picked = pick(rows, args.n)
    md = f"# Fallos analizados: {args.results.stem} ({args.arch}, {args.budget} preguntas)\n\n"
    md += "\n".join(render(g, r, k, gold.get(r.persona_id, {})) for g, r, k in picked) or "Sin fallos.\n"
    print(md)
    if args.out:
        args.out.write_text(md, encoding="utf-8")


if __name__ == "__main__":
    main()
