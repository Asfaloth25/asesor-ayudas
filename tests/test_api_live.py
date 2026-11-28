"""W6: the API as the live demo needs it (simulated interview, honest /health, limits)."""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient
from pydantic import TypeAdapter

from asesor.api import app as api
from asesor.contracts import Event

EVENT = TypeAdapter(Event)


@pytest.fixture
def client(monkeypatch):
    monkeypatch.delenv("ASESOR_LLM_BASE_URL", raising=False)  # offline: stub session, citizen says "No sé"
    api._sessions.clear()
    api._health_cache.clear()
    return TestClient(api.app)


def events(response) -> list:
    return [
        EVENT.validate_python(json.loads(line[len("data: ") :]))
        for line in response.text.splitlines()
        if line.startswith("data: ")
    ]


def first_preset(client) -> str:
    return client.get("/presets").json()[0]["persona_id"]


def test_simulate_runs_the_whole_interview_until_the_report(client):
    sid = client.post("/session", json={"budget": 10}).json()["session_id"]
    evs = events(client.post(f"/session/{sid}/simulate", json={"persona_id": first_preset(client)}))
    citizen = [e for e in evs if e.type == "message" and e.role == "citizen"]
    questions = [e for e in evs if e.type == "question"]
    assert questions, "the stub session asks at least one question"
    assert len(citizen) == len(questions) + 1  # narrative + one answer per question
    assert all(e.text == "No sé" for e in citizen[1:])  # offline citizen
    assert [e.type for e in evs][-2:] == ["report", "status"]


def test_simulate_respects_a_zero_budget(client):
    sid = client.post("/session", json={"budget": 0}).json()["session_id"]
    evs = events(client.post(f"/session/{sid}/simulate", json={"persona_id": first_preset(client)}))
    assert not [e for e in evs if e.type == "question"]
    assert "report" in [e.type for e in evs]


def test_health_offline_is_a_demo_with_a_catalog(client):
    body = client.get("/health").json()
    assert body["status"] == "ok" and body["demo"] is True
    assert body["catalog"]["grants"] > 0


def test_health_is_down_when_the_model_does_not_answer(client, monkeypatch):
    monkeypatch.setenv("ASESOR_LLM_BASE_URL", "http://127.0.0.1:9/v1")  # nothing listens there
    body = client.get("/health").json()
    assert body["status"] == "down" and body["demo"] is False


def test_one_stream_at_a_time_per_session(client):
    sid = client.post("/session", json={}).json()["session_id"]
    assert api._claim(sid)  # as if another stream were running
    assert client.post(f"/session/{sid}/message", json={"text": "hola"}).status_code == 409
    api._release(sid)
    assert client.post(f"/session/{sid}/message", json={"text": "hola"}).status_code == 200
    assert sid not in api._busy  # released when the stream ended


def test_a_stream_mark_left_by_a_vanished_client_goes_stale(client, monkeypatch):
    sid = client.post("/session", json={}).json()["session_id"]
    api._busy[sid] = -1e9  # started long ago and never finished (monotonic clock: 0.0 can be recent)
    assert client.post(f"/session/{sid}/message", json={"text": "hola"}).status_code == 200


def test_a_full_registry_evicts_the_least_used_session_instead_of_refusing(client, monkeypatch):
    monkeypatch.setattr(api, "MAX_SESSIONS", 2)
    used = client.post("/session", json={}).json()["session_id"]
    assert client.post(f"/session/{used}/message", json={"text": "hola"}).status_code == 200
    hoarded = client.post("/session", json={}).json()["session_id"]
    newcomer = client.post("/session", json={})
    assert newcomer.status_code == 200  # an empty (hoarded) session made room
    assert hoarded not in api._sessions and used in api._sessions


def test_a_live_conversation_is_never_evicted(client, monkeypatch):
    monkeypatch.setattr(api, "MAX_SESSIONS", 1)
    live = client.post("/session", json={}).json()["session_id"]
    assert client.post(f"/session/{live}/message", json={"text": "hola"}).status_code == 200
    assert client.post("/session", json={}).status_code == 503  # recent conversation keeps its slot
    session, _ = api._sessions[live]
    api._sessions[live] = (session, -1e9)  # quiet for a long time
    assert client.post("/session", json={}).status_code == 200


def test_a_session_that_is_streaming_is_never_evicted(client, monkeypatch):
    monkeypatch.setattr(api, "MAX_SESSIONS", 1)
    sid = client.post("/session", json={}).json()["session_id"]
    assert api._claim(sid)
    assert client.post("/session", json={}).status_code == 503
    api._release(sid)


def test_a_conversation_is_capped_in_turns(client, monkeypatch):
    monkeypatch.setattr(api, "MAX_TURNS", 2)
    sid = client.post("/session", json={"budget": 10}).json()["session_id"]
    assert client.post(f"/session/{sid}/message", json={"text": "uno"}).status_code == 200
    assert client.post(f"/session/{sid}/message", json={"text": "dos"}).status_code == 200
    assert client.post(f"/session/{sid}/message", json={"text": "tres"}).status_code == 413


def test_limits_protect_the_shared_endpoint(client, monkeypatch):
    monkeypatch.setattr(api, "MAX_SESSIONS", 1)
    sid = client.post("/session", json={}).json()["session_id"]
    long = "a" * (api.MAX_MESSAGE_CHARS + 1)
    assert client.post(f"/session/{sid}/message", json={"text": long}).status_code == 413


def test_an_edited_fact_sheet_is_capped_as_a_whole(client):
    sid = client.post("/session", json={}).json()["session_id"]

    def put(facts, municipality="Madrid"):
        sheet = {"municipality": municipality, "facts": facts}
        return client.put(f"/session/{sid}/facts", json=sheet).status_code

    fact = {"id": "e1", "text": "x" * 100, "origin": "edited"}
    assert put([fact]) == 200
    assert put([fact] * (api.MAX_FACTS + 1)) == 413  # many facts, each one short
    assert put([{**fact, "text": "x" * 1900}] * 5) == 413  # each under the cap, too long together
    assert put([fact], municipality="M" * 101) == 413
