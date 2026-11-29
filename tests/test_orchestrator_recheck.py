"""Orchestrator loop (design 7): recheck once when the interview stops with questions left."""

from __future__ import annotations

import json

from asesor.agents.session import Session
from asesor.contracts import GrantAssessment, QuestionEvent, ReportEvent, RequirementMark
from asesor.grants import load_grants
from asesor.llm import FakeLLM

GRANTS = load_grants(only_reviewed=False)
PARO = next(g for g in GRANTS if g.id == "es-sepe-prestacion-desempleo")


def _router(messages):
    """Interviewer stops at once; assessors cannot decide anything; the recheck asks."""
    system = messages[0]["content"]
    user = json.loads(messages[1]["content"])
    if "entrevistador" in system:
        if "instruccion" in user:
            assert user["requisitos_a_decidir"]  # the pending topics, not every requirement
            return json.dumps({"new_facts": [], "done": False, "question": "¿Cuánto ganas al mes?",
                               "options": ["Nada", "Menos de 900 €"]})  # fmt: skip
        return json.dumps({"new_facts": ["vive en Madrid"], "municipality": "Madrid", "done": True})
    if "evaluador" in system:
        reqs = user["ayuda"]["requisitos"]
        return json.dumps(
            {"marks": [{"requirement_id": r["requirement_id"], "mark": "unknown"} for r in reqs]}
        )
    return '{"answer": "No sé"}'


def _drive(session: Session, first: str) -> tuple[ReportEvent | None, int]:
    text, report, asked = first, None, 0
    for _ in range(10):
        q = None
        for e in session.send(text):
            if isinstance(e, QuestionEvent):
                q, asked = e, asked + 1
            elif isinstance(e, ReportEvent):
                report = e
        if q is None:
            break
        text = "No sé"
    return report, asked


def test_orchestrator_rechecks_once_when_the_interview_stops_early(monkeypatch):
    monkeypatch.delenv("ASESOR_RECHECK", raising=False)
    monkeypatch.setenv("ASESOR_RECHECKS", "1")
    s = Session("multi", budget=5, grants=GRANTS, llm=FakeLLM(reply=_router))
    report, asked = _drive(s, "hola, vivo en madrid")
    assert asked == 1 and report is not None  # one extra question, then the report (one recheck)
    assert {g.section for g in report.grants} == {"podrias"}


def test_orchestrator_keeps_asking_while_something_can_change(monkeypatch):
    """Default: up to 3 rechecks, so a 3-fact first message no longer ends with 0 questions."""
    monkeypatch.delenv("ASESOR_RECHECK", raising=False)
    monkeypatch.delenv("ASESOR_RECHECKS", raising=False)
    s = Session("multi", budget=5, grants=GRANTS, llm=FakeLLM(reply=_router))
    report, asked = _drive(s, "hola, vivo en madrid")
    assert asked == 3 and report is not None


def test_recheck_can_be_turned_off_for_the_ablation(monkeypatch):
    monkeypatch.setenv("ASESOR_RECHECK", "0")
    s = Session("multi", budget=5, grants=GRANTS, llm=FakeLLM(reply=_router))
    report, asked = _drive(s, "hola, vivo en madrid")
    assert asked == 0 and report is not None


def test_no_recheck_without_budget(monkeypatch):
    monkeypatch.delenv("ASESOR_RECHECK", raising=False)
    s = Session("multi", budget=0, grants=GRANTS, llm=FakeLLM(reply=_router))
    report, asked = _drive(s, "hola, vivo en madrid")
    assert asked == 0 and report is not None


def test_pending_topics_skip_grants_that_are_already_out():
    unchangeable = next(r for r in PARO.requirements if not r.changeable)
    no = RequirementMark(requirement_id=unchangeable.id, mark="no", fact_ids=["f1"], explanation="")
    out = GrantAssessment(grant_id=PARO.id, marks=[no])
    still_open = GrantAssessment(grant_id=PARO.id, marks=[])
    assert Session.pending_topics([PARO], [out]) == []
    assert len(Session.pending_topics([PARO], [still_open])) == len(PARO.requirements)
