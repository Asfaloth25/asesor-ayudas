from __future__ import annotations

from datetime import date

import pytest

from asesor.contracts import Convocatoria, Grant, Jurisdiction, Requirement


def make_grant(*reqs: tuple[str, bool], convocatoria: Convocatoria | None = None) -> Grant:
    """Grant with requirements given as (id, changeable)."""
    return Grant(
        id="test-grant",
        name="Ayuda de prueba",
        jurisdiction=Jurisdiction(level="estatal"),
        official_url="https://example.org",
        sources=["src"],
        convocatoria=convocatoria,
        reviewed=True,
        requirements=[
            Requirement(
                id=rid,
                legal_text="legal",
                plain_text="plain",
                changeable=changeable,
                how_to_change="cámbialo" if changeable else None,
                citation="src",
            )
            for rid, changeable in reqs
        ],
    )


@pytest.fixture
def grant() -> Grant:
    """r1 and r2 changeable, r3 not."""
    return make_grant(("r1", True), ("r2", True), ("r3", False))


@pytest.fixture
def today() -> date:
    return date(2026, 11, 27)
