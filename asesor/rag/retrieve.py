"""Retrieval over the official corpus (interface 2). Owner: W2.

STUB: returns no chunks. An empty list is a valid answer, so W3 can build against it.
To do (W2): ingest data/corpus, chunk, BM25 + hybrid index, tagged {grant_id, source_id, ...}.
"""

from __future__ import annotations

from asesor.contracts import Chunk

_INDEX: dict[str, Chunk] = {}


def retrieve(grant_id: str, query: str, k: int = 4) -> list[Chunk]:
    """Top-k chunks from that grant's sources only. Every returned id must resolve in get_chunk."""
    return [c for c in _INDEX.values() if c.grant_id == grant_id][:k]


def get_chunk(chunk_id: str) -> Chunk:
    """Resolve a chunk id (used to check citations). Raises KeyError if it does not exist."""
    return _INDEX[chunk_id]
