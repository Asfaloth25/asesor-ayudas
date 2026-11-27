"""Retrieval over the official corpus (interface 2). Owner: W2.

Hybrid retrieval restricted to the grant's documents (data/corpus/corpus.yaml):
- BM25 over a Spanish-normalised bag of words (exact legal terms);
- dense cosine similarity with a multilingual MiniLM (paraphrases: "el paro" ~ "prestación
  por desempleo");
- fused with reciprocal rank fusion (RRF), which needs no score calibration.

ASESOR_RAG_MODE = hybrid (default) | bm25 | off. Without a built corpus (asesor.rag.corpus)
retrieve returns [] , which is a valid answer.
"""

from __future__ import annotations

import json
import math
import os
import re
import threading
import unicodedata
from collections import Counter
from pathlib import Path

from asesor.contracts import Chunk

CHUNKS_DIR = Path(__file__).resolve().parents[2] / "data" / "corpus" / "chunks"
RRF_K = 60

_STOP = set(
    "a al algo con como de del el en entre es esta este la las lo los no o para por que se si sin "
    "su sus un una uno y ya le les ha han ser sea sean haya cuando cual cuyo dicha dicho dichos "
    "mismo misma este esta estos estas otro otra otros otras sobre segun tambien".split()
)


def tokenize(text: str) -> list[str]:
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return [t for t in re.findall(r"[a-z0-9]+", text) if t not in _STOP and len(t) > 1]


class BM25:
    def __init__(self, docs: list[list[str]], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.tf = [Counter(d) for d in docs]
        self.len = [len(d) for d in docs]
        self.avg = sum(self.len) / max(1, len(docs))
        df = Counter(t for d in docs for t in set(d))
        n = len(docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def scores(self, query: list[str], ids: list[int]) -> dict[int, float]:
        out = {}
        for i in ids:
            tf, s = self.tf[i], 0.0
            for t in query:
                if t in tf:
                    f = tf[t]
                    s += (
                        self.idf[t]
                        * f
                        * (self.k1 + 1)
                        / (f + self.k1 * (1 - self.b + self.b * self.len[i] / self.avg))
                    )
            out[i] = s
        return out


class Index:
    def __init__(self, rows: list[dict], embeddings=None, embedder=None):
        self.rows = rows
        self.bm25 = BM25([tokenize(r["text"]) for r in rows])
        self.by_grant: dict[str, list[int]] = {}
        for i, r in enumerate(rows):
            for g in r["grants"]:
                self.by_grant.setdefault(g, []).append(i)
        self.emb = embeddings
        self._embedder = embedder

    def _dense(self, query: str, ids: list[int]) -> dict[int, float]:
        if self.emb is None:
            return {}
        with _LOCK:
            if self._embedder is None:
                from asesor.rag.corpus import embedder

                self._embedder = embedder()
        import numpy as np

        q = np.array(next(iter(self._embedder.embed([query]))), dtype="float32")
        q /= np.linalg.norm(q)
        sims = self.emb[ids] @ q
        return {i: float(s) for i, s in zip(ids, sims, strict=True)}

    def rankings(self, ids: list[int], query: str, mode: str) -> list[list[int]]:
        """One ranking per method used by `mode` (bm25 | dense | hybrid)."""
        out = []
        if mode in ("bm25", "hybrid"):
            bm = self.bm25.scores(tokenize(query), ids)
            out.append(sorted((i for i in ids if bm[i] > 0), key=lambda i: -bm[i]))
        if mode in ("dense", "hybrid"):
            dense = self._dense(query, ids)
            if dense:
                out.append(sorted(ids, key=lambda i: -dense[i]))
        return out

    def search(self, grant_id: str, query: str | list[str], k: int, mode: str) -> list[tuple[int, float]]:
        """RRF over every (query, method) ranking. Several queries = original + rewritten."""
        ids = self.by_grant.get(grant_id, [])
        if not ids or mode == "off":
            return []
        queries = [query] if isinstance(query, str) else [q for q in query if q]
        rankings = [r for q in queries for r in self.rankings(ids, q, mode)]
        fused: dict[int, float] = {}
        for ranking in rankings:
            for rank, i in enumerate(ranking):
                fused[i] = fused.get(i, 0.0) + 1.0 / (RRF_K + rank + 1)
        return sorted(fused.items(), key=lambda x: -x[1])[:k]


_LOCK = threading.Lock()
_STATE: dict[str, object] = {}


def _index() -> Index | None:
    with _LOCK:
        if "index" not in _STATE:
            path = CHUNKS_DIR / "chunks.jsonl"
            if not path.exists():
                _STATE["index"] = None
            else:
                rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
                emb = None
                if (CHUNKS_DIR / "embeddings.npy").exists():
                    import numpy as np

                    emb = np.load(CHUNKS_DIR / "embeddings.npy")
                _STATE["index"] = Index(rows, emb)
        return _STATE["index"]  # type: ignore[return-value]


def is_ready() -> bool:
    """True when a built corpus is loaded (asesor.rag.corpus has been run)."""
    return _index() is not None


def set_index(index: Index | None) -> None:
    """Replace the loaded index (tests)."""
    with _LOCK:
        _STATE["index"] = index


def _chunk(row: dict, grant_id: str, score: float) -> Chunk:
    return Chunk(
        chunk_id=f"{grant_id}|{row['chunk_id']}",
        grant_id=grant_id,
        source_id=row["doc_id"],
        url=row["url"],
        text=row["text"],
        score=score,
    )


def retrieve(grant_id: str, query: str, k: int = 4) -> list[Chunk]:
    """Top-k chunks from that grant's sources only. Every returned id must resolve in get_chunk."""
    return retrieve_multi(grant_id, [query], k)


def retrieve_multi(grant_id: str, queries: list[str], k: int = 4, mode: str | None = None) -> list[Chunk]:
    """Like `retrieve`, fusing several phrasings of one need (e.g. the citizen's words and an
    LLM rewrite into legal terms, see asesor.rag.rewrite)."""
    idx = _index()
    if idx is None:
        return []
    mode = mode or os.environ.get("ASESOR_RAG_MODE", "hybrid")
    return [_chunk(idx.rows[i], grant_id, s) for i, s in idx.search(grant_id, queries, k, mode)]


def get_chunk(chunk_id: str) -> Chunk:
    """Resolve a chunk id (used to check citations). Raises KeyError if it does not exist.

    The returned chunk carries score 0.0: scores belong to a query, not to the chunk.
    """
    idx = _index()
    grant_id, _, raw = chunk_id.partition("|")
    if idx is not None:
        for row in idx.rows:
            if row["chunk_id"] == raw and grant_id in row["grants"]:
                return _chunk(row, grant_id, 0.0)
    raise KeyError(chunk_id)
