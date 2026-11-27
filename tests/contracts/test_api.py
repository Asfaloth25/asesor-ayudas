"""Interfaces 6-7: HTTP API and SSE events."""

from __future__ import annotations

import json

from fastapi.testclient import TestClient
from pydantic import TypeAdapter

from asesor.api.app import app
from asesor.contracts import Event

client = TestClient(app)
EVENT = TypeAdapter(Event)


def sse_events(response) -> list:
    return [
        EVENT.validate_python(json.loads(line[len("data: ") :]))
        for line in response.text.splitlines()
        if line.startswith("data: ")
    ]


def test_health_shape():
    body = client.get("/health").json()
    assert body["status"] in ("ok", "down")
    assert set(body) >= {"status", "owner", "model", "archs", "commit"}


def test_cors_allows_ngrok_header():
    r = client.options(
        "/health",
        headers={
            "Origin": "https://example.org",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "ngrok-skip-browser-warning",
        },
    )
    assert r.status_code == 200


def test_session_message_streams_valid_events():
    sid = client.post("/session", json={"arch": "multi", "budget": 0}).json()["session_id"]
    r = client.post(f"/session/{sid}/message", json={"text": "vivo en Madrid"})
    assert r.headers["content-type"].startswith("text/event-stream")
    types = [e.type for e in sse_events(r)]
    assert "report" in types and types[-1] == "status"


def test_facts_edit_streams_report():
    sid = client.post("/session", json={}).json()["session_id"]
    r = client.put(f"/session/{sid}/facts", json={"municipality": "Madrid", "facts": []})
    assert "report" in [e.type for e in sse_events(r)]


def test_presets_and_simulate():
    presets = client.get("/presets").json()
    assert presets and {"persona_id", "label"} <= set(presets[0])
    sid = client.post("/session", json={}).json()["session_id"]
    r = client.post(f"/session/{sid}/simulate", json={"persona_id": presets[0]["persona_id"]})
    events = sse_events(r)
    assert events[0].type == "message" and events[0].role == "citizen"


def test_unknown_session_is_404():
    assert client.post("/session/nope/message", json={"text": "x"}).status_code == 404
