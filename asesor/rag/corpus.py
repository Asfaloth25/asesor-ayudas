"""Build the RAG corpus (W2): fetch BOE norms, chunk by apartado, embed.

    uv run python -m asesor.rag.corpus            # chunks + embeddings
    uv run python -m asesor.rag.corpus --no-embed # chunks only (BM25)

Reads data/corpus/corpus.yaml and writes data/corpus/chunks/ (gitignored):
- chunks.jsonl: one chunk per line {chunk_id, doc_id, url, article, text, grants}
- embeddings.npy: one normalised vector per chunk, same order (hybrid retrieval)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import httpx
import yaml

ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / "data" / "corpus" / "corpus.yaml"
OUT = ROOT / "data" / "corpus" / "chunks"
API = "https://www.boe.es/datosabiertos/api/legislacion-consolidada/id/{id}/texto"
EMBED_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
MAX_CHARS = 1400

_ART = re.compile(r"^Artículo\s+(\d+)(?:\s*(bis|ter|quater))?\.?\s*(.*)", re.IGNORECASE)
_APARTADO = re.compile(r"^\d+\.\s")


def _in_range(n: int, spec: str) -> bool:
    if spec == "all":
        return True
    lo, hi = (int(x) for x in spec.split("-"))
    return lo <= n <= hi


def fetch_norm(boe_id: str) -> ET.Element:
    r = httpx.get(API.format(id=boe_id), headers={"Accept": "application/xml"}, timeout=120)
    r.raise_for_status()
    return ET.fromstring(r.content)


def _paragraphs(bloque: ET.Element) -> list[str]:
    versions = bloque.findall("version")
    if not versions:
        return []
    out = []
    for p in versions[-1].iter("p"):
        if "nota" in (p.get("class") or ""):
            continue  # editorial notes ("Se modifica por...")
        text = " ".join("".join(p.itertext()).split())
        if text:
            out.append(text)
    return out


def chunk_norm(root: ET.Element, doc: dict) -> list[dict]:
    """Articles in range (and annexes if asked) -> chunks of whole apartados, <= MAX_CHARS."""
    chunks: list[dict] = []
    url = f"https://www.boe.es/buscar/act.php?id={doc['boe']}"
    for b in root.iter("bloque"):
        paras = _paragraphs(b)
        if not paras:
            continue
        m = _ART.match(paras[0])
        if b.get("tipo") == "precepto" and m:
            if not _in_range(int(m.group(1)), str(doc.get("articles", "all"))):
                continue
            label = f"Artículo {m.group(1)}{(' ' + m.group(2)) if m.group(2) else ''}"
        elif (
            doc.get("annexes")
            and b.get("tipo") == "encabezado"
            and (b.get("titulo") or "").startswith("ANEXO")
        ):
            label = b.get("titulo")
        else:
            continue
        header, body = paras[0], paras[1:] or paras[:1]
        groups: list[list[str]] = []
        for p in body:
            if not groups or _APARTADO.match(p) or sum(map(len, groups[-1])) + len(p) > MAX_CHARS:
                groups.append([p])
            else:
                groups[-1].append(p)
        for i, g in enumerate(groups, 1):
            chunks.append(
                {
                    "chunk_id": f"{doc['id']}:{label.replace(' ', '')}:{i}",
                    "doc_id": doc["id"],
                    "url": f"{url}#{b.get('id')}",
                    "article": label,
                    "text": f"{doc['title']}. {header}\n" + "\n".join(g),
                    "grants": doc["grants"],
                }
            )
    return chunks


def embedder():
    """The pretrained MiniLM (ONNX, CPU). Downloaded once into data/corpus/models/ (gitignored)."""
    from fastembed import TextEmbedding

    cache = os.environ.get("FASTEMBED_CACHE_PATH", str(ROOT / "data" / "corpus" / "models"))
    # An explicit thread count stops onnxruntime pinning threads to cores, which fails (one red
    # line per thread) where the scheduler only grants some of them, as in a DGX session.
    try:
        cores = len(os.sched_getaffinity(0))
    except AttributeError:  # not Linux
        cores = os.cpu_count() or 1
    return TextEmbedding(model_name=EMBED_MODEL, cache_dir=cache, threads=min(8, cores))


def embed(texts: list[str]):
    import numpy as np

    model = embedder()
    vecs = np.array(list(model.embed(texts)), dtype="float32")
    return vecs / np.linalg.norm(vecs, axis=1, keepdims=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-embed", action="store_true")
    args = ap.parse_args()
    docs = yaml.safe_load(CORPUS.read_text(encoding="utf-8"))
    cache: dict[str, ET.Element] = {}
    chunks: list[dict] = []
    for doc in docs:
        if doc["boe"] not in cache:
            cache[doc["boe"]] = fetch_norm(doc["boe"])
        got = chunk_norm(cache[doc["boe"]], doc)
        print(f"{doc['id']}: {len(got)} fragmentos")
        chunks += got
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "chunks.jsonl").open("w", encoding="utf-8") as f:
        for c in chunks:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    print(f"{len(chunks)} fragmentos -> {OUT / 'chunks.jsonl'}")
    if not args.no_embed:
        import numpy as np

        np.save(OUT / "embeddings.npy", embed([c["text"] for c in chunks]))
        print(f"embeddings ({EMBED_MODEL}) -> {OUT / 'embeddings.npy'}")


if __name__ == "__main__":
    main()
