"""Label oracle: gold marks and sections from the cards' `oracle` predicates. Owner: W5.

Predicates are Python expressions over the persona's hidden profile, e.g.
`employment.registered_job_seeker == True`. A missing field gives `unknown`.

The gold is what an ideal interview could reach: the fields the persona does not know
(`knows` false, the simulated citizen answers "No sé") are removed before evaluating, so a
requirement that depends on them is `unknown` and the grant can be `podrias`. Pass
`full_information=True` for the marks over the whole hidden profile.
"""

from __future__ import annotations

from types import SimpleNamespace

from asesor.contracts import Grant, GrantAssessment, Mark, Persona, RequirementMark, Section
from asesor.report.sections import compute_section
from eval.citizen import visible_profile


class _Missing(Exception):
    pass


class _NS(SimpleNamespace):
    def __getattr__(self, name):  # only called when the attribute does not exist
        raise _Missing(name)


def _ns(value):
    if isinstance(value, dict):
        return _NS(**{k: _ns(v) for k, v in value.items()})
    return value


def gold_marks(grant: Grant, persona: Persona, full_information: bool = False) -> dict[str, Mark]:
    """Needs a grant loaded with eval_fields=True."""
    profile = persona.hidden_profile if full_information else visible_profile(persona)
    env = {"min": min, "max": max, **{k: _ns(v) for k, v in profile.items()}}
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


def gold_section(grant: Grant, persona: Persona, full_information: bool = False) -> Section:
    marks = gold_marks(grant, persona, full_information)
    a = GrantAssessment(
        grant_id=grant.id,
        marks=[RequirementMark(requirement_id=k, mark=v, explanation="") for k, v in marks.items()],
    )
    return compute_section(grant, a)
