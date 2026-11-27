"""Jurisdiction filter: which grants apply to a municipality. Owner: W4 (orchestrator).

Jurisdiction is data, not code: adding a city means adding its region here and its cards.
"""

from __future__ import annotations

from asesor.contracts import Grant

MUNICIPALITY_REGION: dict[str, str] = {
    "Madrid": "Comunidad de Madrid",
}


def candidate_grants(grants: list[Grant], municipality: str | None) -> list[Grant]:
    """Estatal always; ccaa and municipal only when the municipality is known and matches.

    With no municipality yet, only estatal grants are candidates.
    """
    region = MUNICIPALITY_REGION.get(municipality or "")
    out = []
    for g in grants:
        j = g.jurisdiction
        if j.level == "estatal":
            out.append(g)
        elif j.level == "ccaa" and region and j.region == region:
            out.append(g)
        elif j.level == "municipal" and municipality and j.city == municipality:
            out.append(g)
    return out
