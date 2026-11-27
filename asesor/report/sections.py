"""Deterministic sectioner and application window (interface 4). Owner: W3.

Pure code: the LLM marks requirements, it never picks the section.
"""

from __future__ import annotations

from datetime import date

from asesor.contracts import Grant, GrantAssessment, Mark, Section, Window


def effective_marks(grant: Grant, a: GrantAssessment) -> dict[str, Mark]:
    """One mark per card requirement.

    Marks for requirement ids not in the card are dropped; a missing one counts as `unknown`.
    If a requirement is marked twice, the first mark wins.
    """
    given: dict[str, Mark] = {}
    for m in a.marks:
        given.setdefault(m.requirement_id, m.mark)
    return {r.id: given.get(r.id, "unknown") for r in grant.requirements}


def compute_section(grant: Grant, a: GrantAssessment) -> Section:
    marks = effective_marks(grant, a)
    noes = [rid for rid, m in marks.items() if m == "no"]
    if not noes:
        return "podrias" if "unknown" in marks.values() else "puedes"
    if len(noes) == 1:
        req = next(r for r in grant.requirements if r.id == noes[0])
        if req.changeable:
            return "casi"
    return "no_aplica"


def window_status(grant: Grant, today: date) -> Window:
    c = grant.convocatoria
    if c is None:
        return "permanent"
    return "open" if c.opens <= today <= c.closes else "closed"
