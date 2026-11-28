"""Agents end to end with a scripted FakeLLM (no network)."""

from __future__ import annotations

import json
from datetime import date

from asesor.agents.evaluator import assess_grant
from asesor.agents.session import Session
from asesor.contracts import Fact, FactSheet, Persona, QuestionEvent, ReportEvent
from asesor.grants import load_grants
from asesor.llm import FakeLLM, extract_json
from eval.citizen import visible_profile
from eval.run_eval import run_persona

GRANTS = load_grants(only_reviewed=False)
PARO = next(g for g in GRANTS if g.id == "es-sepe-prestacion-desempleo")


def test_extract_json_handles_think_and_fences():
    assert extract_json('<think>hmm {"x": 0}</think>```json\n{"a": 1}\n```') == {"a": 1}
    assert extract_json('bla {"a": {"b": 2}} bla') == {"a": {"b": 2}}


def test_assess_grant_maps_marks_and_drops_invented_ids():
    reply = {
        "marks": [
            {
                "requirement_id": "inscrito_demandante",
                "mark": "no",
                "fact_ids": ["f1", "f99"],
                "explanation": "x",
            },
            {"requirement_id": "inventado", "mark": "yes", "fact_ids": [], "explanation": "x"},
        ]
    }
    llm = FakeLLM(reply=lambda m: json.dumps(reply))
    facts = FactSheet(facts=[Fact(id="f1", text="no estoy apuntado", origin="citizen")])
    a = assess_grant(facts, PARO, llm)
    assert [m.requirement_id for m in a.marks] == ["inscrito_demandante"]
    assert a.marks[0].fact_ids == ["f1"] and a.marks[0].citation == "boe-lgss-art-266"


def test_a_yes_or_no_without_a_cited_fact_becomes_unknown():
    marks = [
        {"requirement_id": "inscrito_demandante", "mark": "yes", "fact_ids": [], "explanation": "x"},
        {"requirement_id": PARO.requirements[0].id, "mark": "no", "fact_ids": ["f99"], "explanation": "x"},
    ]
    llm = FakeLLM(reply=lambda m: json.dumps({"marks": marks}))
    facts = FactSheet(facts=[Fact(id="f1", text="tengo 40 años", origin="citizen")])
    a = assess_grant(facts, PARO, llm)
    assert {m.mark for m in a.marks} == {"unknown"}  # no stated fact behind either mark
    assert all(m.citation is None and not m.fact_ids for m in a.marks)


def test_assess_grant_repairs_once_then_falls_back_to_unknown():
    replies = iter(["no json", "tampoco"])
    llm = FakeLLM(reply=lambda m: next(replies))
    facts = FactSheet(facts=[Fact(id="f1", text="x", origin="citizen")])
    a = assess_grant(facts, PARO, llm)
    assert {m.mark for m in a.marks} == {"unknown"}
    assert llm.meter.usage.llm_calls == 2


def _router(messages):
    system = messages[0]["content"]
    if "entrevistador" in system:
        user = json.loads(messages[1]["content"])
        if user["preguntas_restantes"] > 0 and len(user["conversacion"]) < 3:
            return json.dumps({"new_facts": ["vive en Madrid"], "municipality": "Madrid", "done": False,
                               "question": "¿Estás apuntado al paro?", "options": ["Sí", "No"]})  # fmt: skip
        return json.dumps({"new_facts": ["no está apuntado"], "done": True})
    if "evaluador" in system:
        user = json.loads(messages[1]["content"])
        reqs = user["ayuda"]["requisitos"]
        first = [h["id"] for h in user["hechos"]["hechos"]][:1]
        return json.dumps({"marks": [{"requirement_id": r["requirement_id"], "mark": "yes", "fact_ids": first}
                                     for r in reqs]})  # fmt: skip
    if "asesor de ayudas" in system:  # single
        user = json.loads(messages[1]["content"])
        if user["preguntas_restantes"] > 0:
            return json.dumps({"new_facts": ["vive en Madrid"], "municipality": "Madrid", "action": "ask",
                               "question": "¿Edad?", "options": ["<35", ">35"]})  # fmt: skip
        first = [h["id"] for h in user["hechos_actuales"]["hechos"]][:1]
        return json.dumps({
            "new_facts": [], "action": "report",
            "assessments": [{"grant_id": g["grant_id"], "marks": [
                {"requirement_id": r["requirement_id"], "mark": "yes", "fact_ids": first}
                for r in g["requisitos"]]} for g in user["ayudas_candidatas"]],
        })  # fmt: skip
    return '{"answer": "No sé"}'


def _drive(session: Session, first: str) -> tuple[ReportEvent | None, int]:
    text, report, asked = first, None, 0
    for _ in range(10):
        q = None
        for e in session.send(text):
            if isinstance(e, QuestionEvent):
                q, asked = e, asked + 1
                assert "No sé" in e.options
            elif isinstance(e, ReportEvent):
                report = e
        if q is None:
            break
        text = "No"
    return report, asked


def test_multi_session_asks_then_reports(monkeypatch):
    # Interview and report flow; the numeric checks have their own tests (tests/test_checks.py).
    monkeypatch.setenv("ASESOR_NUMERIC_CHECK", "0")
    s = Session("multi", budget=5, today=date(2026, 11, 27), grants=GRANTS, llm=FakeLLM(reply=_router))
    report, asked = _drive(s, "hola, vivo en madrid")
    assert asked == 1 and report is not None
    assert s.sheet.municipality == "Madrid"
    assert {g.section for g in report.grants} == {"puedes"}


def test_multi_budget_zero_never_asks():
    s = Session("multi", budget=0, grants=GRANTS, llm=FakeLLM(reply=_router))
    report, asked = _drive(s, "hola")
    assert asked == 0 and report is not None


def test_single_session_respects_budget():
    s = Session("single", budget=2, grants=GRANTS, llm=FakeLLM(reply=_router))
    report, asked = _drive(s, "hola")
    assert asked == 2 and report is not None and report.grants


def test_visible_profile_hides_unknown_fields():
    p = Persona(
        id="x", register="colloquial", narrative="",
        hidden_profile={"archetype": "a", "wealth": {"net_eur": 5}, "age": 30},
        knows={"wealth.net_eur": False},
    )  # fmt: skip
    assert visible_profile(p) == {"wealth": {}, "age": 30}


def test_run_persona_with_fake_llm():
    persona = Persona.model_validate(json.loads(open("data/personas/p000.json", encoding="utf-8").read()))
    row = run_persona(
        persona, "multi", 3, "t", "fake", "abc", FakeLLM(reply=_router), FakeLLM(reply=_router), GRANTS
    )
    assert not row.errors and row.llm_calls > 0 and row.pred
