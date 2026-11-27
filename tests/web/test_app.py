"""The Streamlit page end to end (AppTest), against the mock backend in-process."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

pytest.importorskip("streamlit")

from fastapi.testclient import TestClient  # noqa: E402
from streamlit.testing.v1 import AppTest  # noqa: E402

import web.client as wc  # noqa: E402
from web.mock_backend import app as mock_app  # noqa: E402

APP = str(Path(__file__).resolve().parents[2] / "web" / "app.py")
_RealClient = wc.BackendClient


@pytest.fixture
def page(tmp_path, monkeypatch, request):
    """AppTest with one backend served by the mock (unique URL per test: health is cached)."""
    url = f"http://mock-{request.node.name}"
    f = tmp_path / "backends.json"
    f.write_text(json.dumps([{"name": "main", "owner": "Equipo", "url": url}]), encoding="utf-8")
    monkeypatch.setenv("ASESOR_WEB_BACKENDS_FILE", str(f))
    monkeypatch.setenv("ASESOR_WEB_EXTRA_BACKEND", "")
    monkeypatch.setenv("ASESOR_MOCK_DELAY", "0")
    monkeypatch.setattr(wc, "BackendClient", lambda u, http=None: _RealClient(u, http=TestClient(mock_app)))
    at = AppTest.from_file(APP, default_timeout=30)
    at.run()
    assert not at.exception
    return at


def test_preset_runs_the_automatic_interview_to_a_report(page):
    page.button(key="preset_m1").click().run()
    assert not page.exception
    chat = page.session_state["chat"]
    assert chat.report is not None and {g.section for g in chat.report.grants} == {
        "puedes",
        "podrias",
        "casi",
    }
    assert page.session_state["mode"] == "manual" and page.session_state["pending"] is None
    assert [m["role"] for m in chat.messages].count("citizen") == 3  # narrative + two answers
    assert len(chat.sheet.facts) >= 4
    labels = [e.label for e in page.expander]
    assert len(labels) == len(chat.report.grants)


def test_typing_answers_options_and_editing_facts_reassesses(page):
    page.chat_input(key="chat_in").set_value("vivo en carabanchel con mis dos crios").run()
    chat = page.session_state["chat"]
    assert chat.question is not None and chat.question.n == 1

    page.button(key="opt_1_1").click().run()  # "No"
    chat = page.session_state["chat"]
    assert chat.messages[-2]["text"] == "No" and chat.question.n == 2

    page.button(key="opt_2_2").click().run()  # "No sé" -> report
    chat = page.session_state["chat"]
    subsidio = next(g for g in chat.report.grants if g.grant_id == "es-sepe-subsidio-desempleo")
    assert subsidio.section == "casi"

    page.text_input(key="new_fact").set_value("Inscrita como demandante de empleo")
    next(b for b in page.button if b.label == "Añadir").click().run()
    assert page.session_state["draft"] is not None
    next(b for b in page.button if b.label == "Volver a evaluar").click().run()
    assert not page.exception
    chat = page.session_state["chat"]
    subsidio = next(g for g in chat.report.grants if g.grant_id == "es-sepe-subsidio-desempleo")
    assert subsidio.section == "puedes"
    assert page.session_state["draft"] is None


def test_no_live_backend_means_maintenance(tmp_path, monkeypatch):
    f = tmp_path / "backends.json"
    f.write_text(
        json.dumps([{"name": "main", "owner": "", "url": "https://PENDIENTE.ngrok-free.app"}]),
        encoding="utf-8",
    )
    monkeypatch.setenv("ASESOR_WEB_BACKENDS_FILE", str(f))
    monkeypatch.setenv("ASESOR_WEB_EXTRA_BACKEND", "")
    at = AppTest.from_file(APP, default_timeout=30)
    at.run()
    assert not at.exception
    assert at.chat_input(key="chat_in").disabled
    assert next(b for b in at.button if b.label == "Empezar de cero").disabled
    assert not [b for b in at.button if b.key and b.key.startswith("preset_")]
