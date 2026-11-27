"""W1 data integrity: every citation resolves to a listed source, sources point back to the card."""

from __future__ import annotations

from pathlib import Path

import yaml

from asesor.grants import load_grants
from asesor.jurisdiction import MUNICIPALITY_REGION

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    s["id"]: s for s in yaml.safe_load((ROOT / "data/corpus/sources.yaml").read_text(encoding="utf-8"))
}
GRANTS = load_grants(only_reviewed=False, eval_fields=True)


def test_citations_and_sources_resolve():
    for g in GRANTS:
        for sid in g.sources:
            assert sid in SOURCES, (g.id, sid)
            assert g.id in SOURCES[sid]["grants"], (g.id, sid)
        for r in g.requirements:
            assert r.citation in g.sources, (g.id, r.id, r.citation)


def test_sources_are_official_https_and_licensed():
    for s in SOURCES.values():
        if s["id"].startswith("pendiente"):
            continue
        assert s["url"].startswith(
            ("https://www.boe.es/", "https://boe.es/", "https://www.bocm.es/", "https://bocm.es/")
        )
        assert s.get("licence"), s["id"]


def test_regional_and_city_cards_match_the_jurisdiction_filter():
    regions = set(MUNICIPALITY_REGION.values())
    for g in GRANTS:
        if g.jurisdiction.level == "ccaa":
            assert g.jurisdiction.region in regions, g.id
        if g.jurisdiction.level == "municipal":
            assert g.jurisdiction.city in MUNICIPALITY_REGION, g.id


def test_convocatorias_have_coherent_dates():
    for g in GRANTS:
        c = g.convocatoria
        if c is not None:
            assert c.opens <= c.closes, g.id
