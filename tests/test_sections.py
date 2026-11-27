from __future__ import annotations

from datetime import date

import pytest

from asesor.contracts import Convocatoria, GrantAssessment, RequirementMark
from asesor.report.sections import compute_section, window_status
from tests.conftest import make_grant


def assess(**marks: str) -> GrantAssessment:
    return GrantAssessment(
        grant_id="test-grant",
        marks=[RequirementMark(requirement_id=k, mark=v, explanation="") for k, v in marks.items()],
    )


@pytest.mark.parametrize(
    "marks, expected",
    [
        ({"r1": "yes", "r2": "yes", "r3": "yes"}, "puedes"),
        ({"r1": "yes", "r2": "unknown", "r3": "yes"}, "podrias"),
        ({"r1": "no", "r2": "yes", "r3": "yes"}, "casi"),
        ({"r1": "no", "r2": "unknown", "r3": "yes"}, "casi"),  # ? allowed alongside the one ✗
        ({"r1": "yes", "r2": "yes", "r3": "no"}, "no_aplica"),  # the ✗ is not changeable
        ({"r1": "no", "r2": "no", "r3": "yes"}, "no_aplica"),  # two ✗
    ],
)
def test_section_rules(grant, marks, expected):
    assert compute_section(grant, assess(**marks)) == expected


def test_missing_mark_counts_as_unknown(grant):
    assert compute_section(grant, assess(r1="yes", r2="yes")) == "podrias"


def test_mark_for_unknown_requirement_is_dropped(grant):
    a = assess(r1="yes", r2="yes", r3="yes", invented="no")
    assert compute_section(grant, a) == "puedes"


def test_no_marks_at_all_is_podrias(grant):
    assert compute_section(grant, assess()) == "podrias"


def test_window_permanent(grant, today):
    assert window_status(grant, today) == "permanent"


@pytest.mark.parametrize(
    "day, expected",
    [
        (date(2026, 5, 3), "closed"),
        (date(2026, 5, 4), "open"),  # opens is inclusive
        (date(2026, 6, 15), "open"),  # closes is inclusive
        (date(2026, 6, 16), "closed"),
    ],
)
def test_window_convocatoria(day, expected):
    g = make_grant(
        ("r1", False),
        convocatoria=Convocatoria(opens=date(2026, 5, 4), closes=date(2026, 6, 15)),
    )
    assert window_status(g, day) == expected
