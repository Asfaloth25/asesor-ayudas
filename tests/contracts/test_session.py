"""Interfaces 2-5: retrieval, assessment, session and events."""

from __future__ import annotations

from asesor.agents import assess_grant, new_session
from asesor.contracts import FactSheet, Jurisdiction, QuestionEvent, ReportEvent, StatusEvent
from asesor.grants import load_grants
from asesor.jurisdiction import candidate_grants
from asesor.rag import get_chunk, retrieve


def test_retrieve_only_returns_resolvable_chunks_of_that_grant():
    for c in retrieve("es-sepe-subsidio-desempleo", "paro"):
        assert c.grant_id == "es-sepe-subsidio-desempleo"
        assert get_chunk(c.chunk_id) == c.model_copy(update={"score": 0.0})


def test_assess_grant_marks_every_requirement():
    for g in load_grants(only_reviewed=False):
        a = assess_grant(FactSheet(), g)
        assert a.grant_id == g.id
        assert {m.requirement_id for m in a.marks} == {r.id for r in g.requirements}


def test_jurisdiction_filter(grant):
    def at(level, region=None, city=None):
        return grant.model_copy(
            update={"id": level, "jurisdiction": Jurisdiction(level=level, region=region, city=city)}
        )

    grants = [at("estatal"), at("ccaa", "Comunidad de Madrid"), at("municipal", city="Madrid")]
    assert {g.jurisdiction.level for g in candidate_grants(grants, None)} == {"estatal"}
    assert len(candidate_grants(grants, "Madrid")) == 3
    assert {g.jurisdiction.level for g in candidate_grants(grants, "Getafe")} == {"estatal"}


def test_session_asks_within_budget_then_reports(today):
    s = new_session(budget=10, today=today)
    events = list(s.send("me echaron en marzo y vivo en Madrid"))
    asked = [e for e in events if isinstance(e, QuestionEvent)]
    while asked:
        assert asked[0].n <= asked[0].budget
        events = list(s.send("No sé"))
        asked = [e for e in events if isinstance(e, QuestionEvent)]
    assert any(isinstance(e, ReportEvent) for e in events)
    assert events[-1] == StatusEvent(phase="done")
    assert s.questions_asked <= 10


def test_budget_zero_reports_without_questions(today):
    s = new_session(budget=0, today=today)
    events = list(s.send("hola"))
    assert not any(isinstance(e, QuestionEvent) for e in events)
    assert any(isinstance(e, ReportEvent) for e in events)


def test_edit_facts_reassesses_without_questions(today):
    s = new_session(today=today)
    events = list(s.edit_facts(FactSheet(municipality="Madrid")))
    assert not any(isinstance(e, QuestionEvent) for e in events)
    assert any(isinstance(e, ReportEvent) for e in events)


def test_usage_is_reported(today):
    s = new_session(budget=0, today=today)
    list(s.send("hola"))
    assert s.usage.seconds >= 0 and s.usage.llm_calls >= 0
