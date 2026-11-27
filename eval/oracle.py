"""Label oracle: gold marks and sections from the cards' `oracle` predicates. Owner: W5.

Predicates are Python expressions over the persona's hidden profile, e.g.
`employment.registered_job_seeker == True`. A missing field gives `unknown`.
"""

from __future__ import annotations

from types import SimpleNamespace

from asesor.contracts import Grant, GrantAssessment, Mark, Persona, RequirementMark, Section
from asesor.report.sections import compute_section


class _Missing(Exception):
    pass


class _NS(SimpleNamespace):
    def __getattr__(self, name):  # only called when the attribute does not exist
        raise _Missing(name)


def _ns(value):
    if isinstance(value, dict):
        return _NS(**{k: _ns(v) for k, v in value.items()})
    return value


def gold_marks(grant: Grant, persona: Persona) -> dict[str, Mark]:
    """Needs a grant loaded with eval_fields=True."""
    env = {"min": min, "max": max, **{k: _ns(v) for k, v in persona.hidden_profile.items()}}
    out: dict[str, Mark] = {}
    for r in grant.requirements:
        if not r.oracle:
            out[r.id] = "unknown"
            continue
        try:
            out[r.id] = "yes" if eval(r.oracle, {"__builtins__": {}}, env) else "no"  # noqa: S307 - reviewed cards only
        except (_Missing, NameError):  # missing nested field / missing top-level field
            out[r.id] = "unknown"
    return out


def gold_section(grant: Grant, persona: Persona) -> Section:
    marks = gold_marks(grant, persona)
    a = GrantAssessment(
        grant_id=grant.id,
        marks=[RequirementMark(requirement_id=k, mark=v, explanation="") for k, v in marks.items()],
    )
    return compute_section(grant, a)
