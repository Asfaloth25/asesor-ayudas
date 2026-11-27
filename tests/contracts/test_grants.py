"""Interface 1: grant cards."""

from __future__ import annotations

import pytest
import yaml

from asesor.grants import DEFAULT_DIR, load_grants


def test_all_cards_in_repo_validate():
    grants = load_grants(DEFAULT_DIR, only_reviewed=False, eval_fields=True)
    assert grants, "data/grants should hold at least one card"


def test_eval_fields_stripped_by_default():
    for g in load_grants(DEFAULT_DIR, only_reviewed=False):
        for r in g.requirements:
            assert r.field is None and r.oracle is None


def test_unreviewed_cards_skipped_by_default(tmp_path):
    card = {
        "id": "x-grant",
        "name": "X",
        "jurisdiction": {"level": "estatal"},
        "official_url": "https://example.org",
        "sources": ["s"],
        "reviewed": False,
        "requirements": [],
    }
    (tmp_path / "estatal").mkdir()
    (tmp_path / "estatal" / "x-grant.yaml").write_text(yaml.safe_dump(card))
    assert load_grants(tmp_path) == []
    assert len(load_grants(tmp_path, only_reviewed=False)) == 1


def test_changeable_requires_how_to_change(tmp_path):
    card = {
        "id": "x-grant",
        "name": "X",
        "jurisdiction": {"level": "estatal"},
        "official_url": "https://example.org",
        "sources": ["s"],
        "requirements": [
            {"id": "r", "legal_text": "l", "plain_text": "p", "changeable": True, "citation": "s"}
        ],
    }
    (tmp_path / "x-grant.yaml").write_text(yaml.safe_dump(card))
    with pytest.raises(ValueError):
        load_grants(tmp_path, only_reviewed=False)


def test_id_must_match_file_name(tmp_path):
    card = {
        "id": "other-id",
        "name": "X",
        "jurisdiction": {"level": "estatal"},
        "official_url": "https://example.org",
        "sources": ["s"],
        "requirements": [],
    }
    (tmp_path / "x-grant.yaml").write_text(yaml.safe_dump(card))
    with pytest.raises(ValueError):
        load_grants(tmp_path, only_reviewed=False)
