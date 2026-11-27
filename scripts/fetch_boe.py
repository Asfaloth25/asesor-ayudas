"""Fetch the current consolidated text of BOE articles (W1 corpus).

    uv run python scripts/fetch_boe.py                 # every source in sources.yaml with a `boe` key
    uv run python scripts/fetch_boe.py BOE-A-2015-11724 a274   # one block, printed

Uses the BOE open-data API (legislación consolidada), which returns every version of a block;
we keep the last one. Output goes to data/corpus/raw/<source_id>.txt (gitignored). Spanish
legislation is not subject to copyright (art. 13 LPI), and BOE allows reuse with attribution.
"""

from __future__ import annotations

import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import httpx
import yaml

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ROOT / "data" / "corpus" / "sources.yaml"
RAW = ROOT / "data" / "corpus" / "raw"
API = "https://www.boe.es/datosabiertos/api/legislacion-consolidada/id/{id}/texto/bloque/{block}"


def fetch_block(boe_id: str, block: str) -> tuple[str, str]:
    """Return (text of the latest version, its publication date YYYYMMDD)."""
    r = httpx.get(API.format(id=boe_id, block=block), headers={"Accept": "application/xml"}, timeout=30)
    r.raise_for_status()
    root = ET.fromstring(r.content)
    versions = root.findall(".//version")
    if not versions:
        raise ValueError(f"{boe_id} {block}: no versions in response")
    last = versions[-1]
    lines = ["".join(p.itertext()).strip() for p in last.iter("p")]
    return "\n".join(line for line in lines if line), last.get("fecha_publicacion", "")


def main(argv: list[str]) -> None:
    if len(argv) == 2:
        text, date = fetch_block(*argv)
        print(f"# version {date}\n{text}")
        return
    RAW.mkdir(parents=True, exist_ok=True)
    for src in yaml.safe_load(SOURCES.read_text(encoding="utf-8")):
        boe = src.get("boe")
        if not boe:
            continue
        text, date = fetch_block(boe["id"], boe["block"])
        (RAW / f"{src['id']}.txt").write_text(f"# {src['url']}\n# version {date}\n{text}\n", encoding="utf-8")
        print(f"{src['id']}: {len(text)} chars, version {date}")


if __name__ == "__main__":
    main(sys.argv[1:])
