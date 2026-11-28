"""Check that each card's legal_text is literally in the source it cites (W1 review aid).

    uv run python scripts/verify_cards.py [--out docs/revision_fichas.md]

For every requirement whose `citation` is a BOE source in data/corpus/sources.yaml, the current
consolidated text of that block is fetched (BOE open-data API) and each fragment of
`legal_text` (split on "[...]") must appear in it verbatim, up to whitespace and quote style.
Also checks that the citation exists and that the source lists the grant.

Sources without a `boe` key (BOCM PDFs) are listed as "sin comprobar": review them by hand.
This does not mark anything as reviewed: it tells the human reviewer where to look.
"""

from __future__ import annotations

import argparse
import difflib
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fetch_boe import fetch_block  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
_SPLIT = re.compile(r"\s*\[(?:\.\.\.|…)\]\s*")


def norm(s: str) -> str:
    s = s.replace("“", '"').replace("”", '"').replace("«", '"').replace("»", '"').replace("’", "'")
    return " ".join(s.split())


def fragments(legal_text: str) -> list[str]:
    out = []
    for part in _SPLIT.split(legal_text):
        part = norm(part).strip(" .,;:")
        if len(part) >= 15:
            out.append(part)
    return out


def closest(fragment: str, source: str) -> str:
    """The source passage that best matches a fragment that was not found (for the report)."""
    words = source.split()
    n = max(5, len(fragment.split()))
    best, best_r = "", 0.0
    step = max(1, n // 4)
    for i in range(0, max(1, len(words) - n + 1), step):
        cand = " ".join(words[i : i + n])
        r = difflib.SequenceMatcher(None, fragment, cand).ratio()
        if r > best_r:
            best, best_r = cand, r
    return f"{best_r:.0%}: «{best[:220]}»"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    sources = {
        s["id"]: s for s in yaml.safe_load((ROOT / "data/corpus/sources.yaml").read_text(encoding="utf-8"))
    }
    cache: dict[tuple[str, str], tuple[str, str]] = {}
    rows, problems, unchecked = [], 0, 0
    for path in sorted((ROOT / "data/grants").rglob("*.yaml")):
        card = yaml.safe_load(path.read_text(encoding="utf-8"))
        for req in card["requirements"]:
            src = sources.get(req["citation"])
            where = f"{card['id']} · {req['id']}"
            if src is None:
                rows.append(("✗", where, f"la cita `{req['citation']}` no existe en sources.yaml"))
                problems += 1
                continue
            if card["id"] not in src.get("grants", []):
                rows.append(("✗", where, f"`{src['id']}` no lista esta ayuda en `grants`"))
                problems += 1
            boe = src.get("boe")
            if not boe:
                rows.append(("?", where, f"sin comprobar: `{src['id']}` no es del BOE ({src['url']})"))
                unchecked += 1
                continue
            key = (boe["id"], boe["block"])
            if key not in cache:
                text, date = fetch_block(*key)
                cache[key] = (norm(text), date)
            text, date = cache[key]
            missing = [f for f in fragments(req["legal_text"]) if f not in text]
            if not fragments(req["legal_text"]):
                rows.append(("?", where, "legal_text sin fragmentos comprobables"))
                unchecked += 1
            elif missing:
                problems += 1
                detail = "; ".join(
                    f"no aparece «{m[:120]}» (más parecido {closest(m, text)})" for m in missing
                )
                rows.append(("✗", where, f"`{src['id']}` (versión {date}): {detail}"))
            else:
                rows.append(("✓", where, f"literal en `{src['id']}` (versión {date})"))

    ok = sum(r[0] == "✓" for r in rows)
    lines = [
        "# Revisión automática de las fichas",
        "",
        f"{len(rows)} requisitos: **{ok} literales**, **{problems} con problemas**, "
        f"{unchecked} sin comprobar.",
        "Generado con `uv run python scripts/verify_cards.py --out docs/revision_fichas.md`.",
        "Que un requisito sea literal no lo da por revisado: falta comprobar que el texto llano y",
        "el oráculo dicen lo mismo que la ley.",
        "",
        "| | ficha · requisito | detalle |",
        "|---|---|---|",
        *[f"| {s} | {w} | {d} |" for s, w, d in sorted(rows, key=lambda r: {"✗": 0, "?": 1, "✓": 2}[r[0]])],
    ]
    md = "\n".join(lines) + "\n"
    print(md)
    if args.out:
        args.out.write_text(md, encoding="utf-8")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
