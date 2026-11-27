"""Assessor subagent, one per grant (interface 4). Owner: W3.

STUB: marks every requirement as `unknown`. That is the safe answer the real assessor must
also give whenever the facts do not settle a requirement.
To do (W3): facts + requirement card + retrieve() chunks -> yes/no/unknown, fact_ids, cited.
"""

from __future__ import annotations

from asesor.contracts import FactSheet, Grant, GrantAssessment, RequirementMark


def assess_grant(facts: FactSheet, grant: Grant) -> GrantAssessment:
    return GrantAssessment(
        grant_id=grant.id,
        marks=[
            RequirementMark(
                requirement_id=r.id,
                mark="unknown",
                fact_ids=[],
                explanation="Evaluador pendiente (stub).",
                citation=None,
            )
            for r in grant.requirements
        ],
    )
