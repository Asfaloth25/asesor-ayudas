"""Web client against the real API (skeleton stubs) and the mock backend, offline."""

from __future__ import annotations

import json

import httpx
from fastapi.testclient import TestClient

from asesor.api.app import app as real_app
from asesor.contracts import Fact, FactSheet
from web import mock_backend as mock
from web.backends import label, load_backends, poll
from web.client import UNREACHABLE, BackendClient, parse_sse
from web.mock_backend import app as mock_app


def client(app) -> BackendClient:
    return BackendClient("http://testserver", http=TestClient(app))


def test_parse_sse_skips_noise_and_unknown_events():
    lines = [
        ": keep-alive",
        "",
        'data: {"type": "status", "phase": "interview"}',
        'data: {"type": "something_new", "x": 1}',
        "data: not json",
        'data: {"type": "error", "code": "x", "message": "Fallo"}',
    ]
    assert [e.type for e in parse_sse(lines)] == ["status", "error"]


def test_real_api_session_roundtrip():
    c = client(real_app)
    assert c.health()["status"] == "ok"
    sid = c.new_session("multi", 0)
    events = list(c.send(sid, "vivo en Madrid"))
    types = [e.type for e in events]
    assert "facts" in types and "report" in types and types[-1] == "status"
    sheet = FactSheet(municipality="Madrid", facts=[Fact(id="e1", text="Tengo 40 años", origin="edited")])
    assert "report" in [e.type for e in c.edit_facts(sid, sheet)]


def test_real_api_presets_and_simulate():
    c = client(real_app)
    presets = c.presets()
    assert presets
    sid = c.new_session()
    events = list(c.simulate(sid, presets[0]["persona_id"]))
    assert events[0].type == "message" and events[0].role == "citizen"


def test_lost_session_and_unreachable_backend_become_error_events():
    lost = list(client(real_app).send("no-such-session", "hola"))
    assert [(e.type, e.code) for e in lost] == [("error", "session_lost")]

    def refuse(request):
        raise httpx.ConnectError("refused", request=request)

    down = BackendClient(
        "http://x", http=httpx.Client(base_url="http://x", transport=httpx.MockTransport(refuse))
    )
    assert down.health() == {"status": "down"}
    assert down.presets() == [] and down.new_session() is None
    [err] = list(down.send("s", "hola"))
    assert err.type == "error" and err.message == UNREACHABLE


def test_every_request_sends_the_ngrok_header():
    seen = []

    def handler(request):
        seen.append(request.headers.get("ngrok-skip-browser-warning"))
        return httpx.Response(200, json={"status": "ok"})

    c = BackendClient(
        "http://x", http=httpx.Client(base_url="http://x", transport=httpx.MockTransport(handler))
    )
    c.health()
    c.presets()
    list(c.send("s", "hola"))
    assert seen == ["1", "1", "1"]


def _sections(report) -> dict[str, str]:
    return {g.grant_id: g.section for g in report.grants}


def test_mock_backend_simulates_a_whole_interview(monkeypatch):
    monkeypatch.setenv("ASESOR_MOCK_DELAY", "0")
    c = client(mock_app)
    assert c.health()["demo"] is True
    sid = c.new_session("multi", 10)
    events = list(c.simulate(sid, "m1"))
    types = [e.type for e in events]
    assert types.count("question") == len(mock.SCRIPT) and types[-2:] == ["report", "status"]
    report = next(e for e in events if e.type == "report")
    assert _sections(report) == {
        "es-bono-social-electrico": "puedes",
        "es-inss-ingreso-minimo-vital": "podrias",
        "es-sepe-subsidio-desempleo": "casi",
    }
    # Citations are the cards' real source ids, never placeholders.
    cites = {m.citation for g in report.grants for m in g.marks if m.citation}
    assert cites and all(c.startswith("boe-") and "ejemplo" not in c for c in cites)


def test_mock_marks_never_claim_without_a_stated_fact():
    """The review's rule: ✓ or ✗ only with a fact the citizen said; silence is ?."""
    full = FactSheet(
        municipality="Madrid",
        facts=[Fact(id=i, text=t, origin="citizen") for i, t in mock.SCRIPT_FACTS.items()],
    )
    for a in mock.assess(full):
        for m in a.marks:
            if m.mark != "unknown":
                assert m.fact_ids, (a.grant_id, m.requirement_id)
                assert set(m.fact_ids) <= set(mock.SCRIPT_FACTS)


def test_mock_backend_reassesses_edited_facts(monkeypatch):
    monkeypatch.setenv("ASESOR_MOCK_DELAY", "0")
    c = client(mock_app)
    sid = c.new_session()
    events = list(c.simulate(sid, "m1"))
    sheet = next(e for e in reversed(events) if e.type == "facts").sheet
    # Removing "the electricity contract is in her name" leaves that requirement unsupported.
    without_f9 = sheet.model_copy(update={"facts": [f for f in sheet.facts if f.id != "f9"]})
    report = next(e for e in c.edit_facts(sid, without_f9) if e.type == "report")
    assert _sections(report)["es-bono-social-electrico"] == "podrias"
    # Adding that she registered as a job seeker clears the only ✗ of the subsidy.
    registered = sheet.model_copy(
        update={
            "facts": [*sheet.facts, Fact(id="e1", text="Ya estoy inscrita como demandante", origin="edited")]
        }
    )
    report = next(e for e in c.edit_facts(sid, registered) if e.type == "report")
    assert _sections(report)["es-sepe-subsidio-desempleo"] == "puedes"


def test_mock_backend_only_replays_the_example(monkeypatch):
    c = client(mock_app)
    sid = c.new_session()
    events = list(c.send(sid, "tengo 70 años"))
    assert events[0].type == "message" and "demo" in events[0].text.lower()
    assert [p["persona_id"] for p in c.presets()] == [mock.PRESET_ID]


def test_backends_file_extra_backend_and_polling(tmp_path):
    f = tmp_path / "backends.json"
    f.write_text(
        json.dumps(
            [
                {"name": "main", "owner": "Equipo", "url": "https://PENDIENTE.ngrok-free.app"},
                {"name": "dev/x", "owner": "X", "url": "http://testserver"},
            ]
        ),
        encoding="utf-8",
    )
    backends = load_backends(f, extra_url="http://localhost:8001")
    assert [b.name for b in backends] == ["local", "main", "dev/x"]
    assert not backends[1].configured

    health = poll(backends[1:], client_for=lambda url: client(mock_app))
    assert health["main"]["status"] == "down"  # placeholder URL: never contacted
    assert health["dev/x"]["status"] == "ok"
    assert label(backends[2], health["dev/x"]) == "dev/x · X · respuestas simuladas · multi · mock"
    assert load_backends(tmp_path / "missing.json", extra_url="") == []
