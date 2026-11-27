"""Does query rewriting help retrieval? (W2 experiment)

    uv run python -m eval.rag_rewrite_eval            # original vs manual rewrite (no LLM)
    uv run python -m eval.rag_rewrite_eval --llm      # also Qwen rewrites (DGX)

For each colloquial query in data/eval/rag_queries.yaml and each method (bm25, dense, hybrid),
retrieval runs with: the original query; the rewrite alone; and original + rewrite fused (RRF).
Metrics over the set: hit@3 (a gold article in the top 3) and MRR@5. Writes
results/rag_rewrite.md and prints it.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import yaml

from asesor.grants import load_grants
from asesor.llm import llm_from_env, load_dotenv
from asesor.rag.retrieve import is_ready, retrieve_multi
from asesor.rag.rewrite import rewrite_query

ROOT = Path(__file__).resolve().parent.parent
MODES = ["bm25", "dense", "hybrid"]


def _article(chunk_text: str) -> int | None:
    # Chunk text: "<doc title>. Artículo N. <title>\n..."
    head = chunk_text.split("\n", 1)[0]
    i = head.find("Artículo ")
    if i < 0:
        return None
    num = head[i + 9 :].split(".", 1)[0].split()[0]
    return int(num) if num.isdigit() else None


def rank_of_gold(grant: str, queries: list[str], gold: list[int], mode: str, k: int = 5) -> int | None:
    for r, c in enumerate(retrieve_multi(grant, queries, k=k, mode=mode), 1):
        if _article(c.text) in gold:
            return r
    return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--llm", action="store_true", help="rewrite with the configured LLM (Qwen)")
    ap.add_argument("--set", type=Path, default=ROOT / "data" / "eval" / "rag_queries.yaml")
    ap.add_argument("--out", type=Path, default=ROOT / "results" / "rag_rewrite.md")
    args = ap.parse_args()
    load_dotenv(str(ROOT / ".env"))
    if not is_ready():
        raise SystemExit("Falta el corpus: uv run python -m asesor.rag.corpus")
    items = yaml.safe_load(args.set.read_text(encoding="utf-8"))
    names = {g.id: g.name for g in load_grants(only_reviewed=False)}

    llm = llm_from_env() if args.llm else None
    if args.llm and llm is None:
        raise SystemExit("--llm necesita ASESOR_LLM_BASE_URL en .env")
    sources = {"manual": lambda it: it["manual"]}
    if llm is not None:
        cache: dict[str, str | None] = {}

        def qwen(it):
            if it["q"] not in cache:
                cache[it["q"]] = rewrite_query(it["q"], llm, names.get(it["grant"]))
            return cache[it["q"]]

        sources["qwen"] = qwen

    variants: list[tuple[str, callable]] = [("original", lambda it: [it["q"]])]
    for name, fn in sources.items():
        variants.append((f"solo {name}", lambda it, fn=fn: [fn(it) or it["q"]]))
        variants.append((f"original + {name}", lambda it, fn=fn: [it["q"], fn(it)]))

    table: dict[tuple[str, str], list[int | None]] = {}
    per_query: list[str] = []
    for it in items:
        row = [f"| {it['q']} | {', '.join(map(str, it['gold']))} "]
        for vname, vf in variants:
            qs = [q for q in vf(it) if q]
            for mode in MODES:
                r = rank_of_gold(it["grant"], qs, it["gold"], mode)
                table.setdefault((vname, mode), []).append(r)
            row.append(f"| {table[(vname, 'hybrid')][-1] or '—'} ")
        per_query.append("".join(row) + "|")

    n = len(items)

    def hit3(rs):
        return sum(1 for r in rs if r and r <= 3) / n

    def mrr(rs):
        return sum(1 / r for r in rs if r) / n

    lines = [
        f"# Reescritura de consultas para el RAG ({n} consultas coloquiales)",
        "",
        "hit@3 = el artículo correcto sale entre los 3 primeros; "
        "MRR@5 = media de 1/posición (0 si no sale en 5).",
        "",
        "| consulta | "
        + " | ".join(f"{m} hit@3" for m in MODES)
        + " | "
        + " | ".join(f"{m} MRR" for m in MODES)
        + " |",
        "|---|" + "---|" * (2 * len(MODES)),
    ]
    for vname, _ in variants:
        cells = [f"{100 * hit3(table[(vname, m)]):.0f} %" for m in MODES] + [
            f"{mrr(table[(vname, m)]):.2f}" for m in MODES
        ]
        lines.append(f"| {vname} | " + " | ".join(cells) + " |")
    lines += [
        "",
        "## Posición del primer acierto por consulta (híbrido)",
        "",
        "| consulta | artículo | " + " | ".join(v for v, _ in variants) + " |",
        "|---|---|" + "---|" * len(variants),
        *per_query,
    ]
    if llm is not None:
        lines += ["", "## Reescrituras de Qwen", "", "| consulta | reescritura |", "|---|---|"]
        lines += [f"| {it['q']} | {sources['qwen'](it) or '(falló)'} |" for it in items]
        u = llm.meter.usage
        lines += [
            "",
            f"Coste de reescribir: {u.llm_calls} llamadas, "
            f"{u.tokens_in + u.tokens_out} tokens, {u.seconds:.0f} s.",
        ]
    md = "\n".join(lines) + "\n"
    args.out.parent.mkdir(exist_ok=True)
    args.out.write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
