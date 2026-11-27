"""Build the `report` event (interface 6) from cards and assessments. Owner: W3.

Pure code: the section and window come from asesor.report.sections, never from the LLM.
`no_aplica` grants are left out of the report (hidden bucket).
"""

from __future__ import annotations

from datetime import date

from asesor.contracts import Grant, GrantAssessment, ReportEvent, ReportGrant, ReportMark
from asesor.report.sections import compute_section, window_status


def build_report(grants: list[Grant], assessments: list[GrantAssessment], today: date) -> ReportEvent:
    by_id = {a.grant_id: a for a in assessments}
    out: list[ReportGrant] = []
    for g in grants:
        a = by_id.get(g.id, GrantAssessment(grant_id=g.id, marks=[]))
        section = compute_section(g, a)
        if section == "no_aplica":
            continue
        given = {}
        for m in a.marks:
            given.setdefault(m.requirement_id, m)
        marks = []
        for r in g.requirements:
            m = given.get(r.id)
            marks.append(
                ReportMark(
                    requirement_id=r.id,
                    plain_text=r.plain_text,
                    legal_text=r.legal_text,
                    mark=m.mark if m else "unknown",
                    explanation=m.explanation if m else "",
                    citation=m.citation if m else None,
                    how_to_change=r.how_to_change,
                )
            )
        out.append(
            ReportGrant(
                grant_id=g.id,
                name=g.name,
                jurisdiction=g.jurisdiction,
                section=section,
                window=window_status(g, today),
                official_url=g.official_url,
                marks=marks,
            )
        )
    return ReportEvent(grants=out)
