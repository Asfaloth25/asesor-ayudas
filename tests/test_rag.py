"""W2: chunking, BM25, hybrid fusion and grant isolation (no network, no model download)."""

from __future__ import annotations

import xml.etree.ElementTree as ET

import numpy as np
import pytest

from asesor.rag.corpus import chunk_norm
from asesor.rag.retrieve import Index, get_chunk, retrieve, set_index, tokenize

XML = """<response><data><texto>
<bloque id="a5" tipo="precepto"><version><p class="articulo">Artículo 5. Otra cosa.</p>
<p class="parrafo">Texto irrelevante.</p></version></bloque>
<bloque id="a1-2" tipo="precepto"><version><p class="articulo">Artículo 10. Requisitos.</p>
<p class="parrafo">1. Tener residencia legal en España durante un año.</p>
<p class="parrafo_2">a) Salvo menores.</p>
<p class="parrafo">2. Carecer de rentas suficientes.</p>
<p class="nota_pie">Se modifica por la Ley X.</p></version></bloque>
</texto></data></response>"""


def test_chunk_norm_splits_by_apartado_filters_range_and_notes():
    doc = {"id": "d", "boe": "BOE-X", "title": "Ley X", "articles": "10-11", "grants": ["g"]}
    chunks = chunk_norm(ET.fromstring(XML), doc)
    assert [c["chunk_id"] for c in chunks] == ["d:Artículo10:1", "d:Artículo10:2"]
    assert "Salvo menores" in chunks[0]["text"] and "Se modifica" not in chunks[1]["text"]
    assert chunks[0]["url"].endswith("#a1-2")


def test_tokenize_strips_accents_and_stopwords():
    assert tokenize("La prestación por DESEMPLEO") == ["prestacion", "desempleo"]


ROWS = [
    {
        "chunk_id": "c1",
        "doc_id": "d1",
        "url": "u",
        "text": "responsabilidades familiares hijos a cargo",
        "grants": ["g1"],
    },
    {
        "chunk_id": "c2",
        "doc_id": "d1",
        "url": "u",
        "text": "cuantía de la ayuda 250 euros mensuales",
        "grants": ["g1"],
    },
    {
        "chunk_id": "c3",
        "doc_id": "d2",
        "url": "u",
        "text": "responsabilidades familiares en otra ayuda",
        "grants": ["g2"],
    },
]


class _FakeEmbedder:
    """'dinero' lands next to the 'cuantía' chunk, as a multilingual model would."""

    def embed(self, texts):
        for t in texts:
            yield [1.0, 0.0] if "dinero" in t else [0.0, 1.0]


@pytest.fixture
def index():
    emb = np.array([[0.0, 1.0], [1.0, 0.0], [0.0, 1.0]], dtype="float32")
    set_index(Index(ROWS, emb, _FakeEmbedder()))
    yield
    set_index(None)


def test_bm25_finds_exact_terms_only_within_the_grant(index, monkeypatch):
    monkeypatch.setenv("ASESOR_RAG_MODE", "bm25")
    got = retrieve("g1", "responsabilidades familiares", k=5)
    assert [c.chunk_id for c in got] == ["g1|c1"]
    assert all(c.grant_id == "g1" for c in got)
    assert get_chunk(got[0].chunk_id) == got[0].model_copy(update={"score": 0.0})


def test_hybrid_recovers_paraphrase_bm25_misses(index, monkeypatch):
    monkeypatch.setenv("ASESOR_RAG_MODE", "bm25")
    assert retrieve("g1", "cuánto dinero me dan", k=1) == []
    monkeypatch.setenv("ASESOR_RAG_MODE", "hybrid")
    assert retrieve("g1", "cuánto dinero me dan", k=1)[0].chunk_id == "g1|c2"


def test_retrieve_multi_fuses_original_and_rewrite(index):
    from asesor.rag.retrieve import retrieve_multi

    got = retrieve_multi("g1", ["me tocan los críos", "responsabilidades familiares"], k=1, mode="bm25")
    assert got[0].chunk_id == "g1|c1"


def test_rewrite_query_uses_llm_and_falls_back():
    import json

    from asesor.llm import FakeLLM
    from asesor.rag.rewrite import rewrite_query

    llm = FakeLLM(reply=lambda m: json.dumps({"consulta": "situación legal de desempleo"}))
    assert rewrite_query("me echaron del curro", llm) == "situación legal de desempleo"
    assert rewrite_query("me echaron", None) is None
    assert rewrite_query("x", FakeLLM(reply=lambda m: "no json")) is None


def test_get_chunk_unknown_or_wrong_grant_raises(index):
    with pytest.raises(KeyError):
        get_chunk("g2|c1")
