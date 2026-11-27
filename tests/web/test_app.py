"""The Streamlit page end to end (AppTest), against backends served in-process."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

pytest.importorskip("streamlit")

from fastapi.testclient import TestClient  # noqa: E402
from streamlit.testing.v1 import AppTest  # noqa: E402

import web.client as wc  # noqa: E402
from asesor.api.app import app as real_app  # noqa: E402
from web.mock_backend import app as mock_app  # noqa: E402

APP = str(Path(__file__).resolve().parents[2] / "web" / "app.py")
_RealClient = wc.BackendClient


@pytest.fixture
def open_page(tmp_path, monkeypatch, request):
    """open_page(asgi_app) -> AppTest with one backend served by that app.

    Each test gets its own backend URL because /health is cached by URL.
    """

    def make(asgi_app) -> AppTest:
        f = tmp_path / "backends.json"
        url = f"http://backend-{request.node.name}"
        f.write_text(json.dumps([{"name": "main", "owner": "Equipo", "url": url}]), encoding="utf-8")
        monkeypatch.setenv("ASESOR_WEB_BACKENDS_FILE", str(f))
        monkeypatch.setenv("ASESOR_WEB_EXTRA_BACKEND", "")
        monkeypatch.setenv("ASESOR_MOCK_DELAY", "0")
        monkeypatch.setattr(
            wc, "BackendClient", lambda u, http=None: _RealClient(u, http=TestClient(asgi_app))
        )
        at = AppTest.from_file(APP, default_timeout=30)
        at.run()
        assert not at.exception
        return at

    return make


def html_text(at: AppTest) -> str:
    return " ".join(str(getattr(h, "proto", h)) for h in at.get("html"))


def sections(at: AppTest) -> dict[str, str]:
    return {g.grant_id: g.section for g in at.session_state["chat"].report.grants}


def test_demo_backend_is_labelled_and_replays_the_example(open_page):
    page = open_page(mock_app)
    text = html_text(page)
    assert "Demo con respuestas simuladas" in text and "Asistente disponible" not in text
    assert page.chat_input(key="chat_in").disabled  # the demo cannot answer free text

    page.button(key="preset_m1").click().run()
    assert not page.exception
    chat = page.session_state["chat"]
    assert sections(page) == {
        "es-bono-social-electrico": "puedes",
        "es-inss-ingreso-minimo-vital": "podrias",
        "es-sepe-subsidio-desempleo": "casi",
    }
    assert page.session_state["mode"] == "manual" and page.session_state["pending"] is None
    assert [m["role"] for m in chat.messages].count("citizen") == 7  # narrative + six answers
    assert len(page.expander) == len(chat.report.grants)
    assert "Entrevista completada en 6 preguntas" in html_text(page)

    # Deleting the fact a ✓ rests on turns it into ? on re-assessment.
    next(b for b in page.button if b.key == "del_f9").click().run()
    assert page.session_state["draft"] is not None
    next(b for b in page.button if b.label == "Volver a evaluar").click().run()
    assert not page.exception
    assert sections(page)["es-bono-social-electrico"] == "podrias"
    assert page.session_state["draft"] is None


def test_real_api_typing_options_and_adding_facts(open_page):
    page = open_page(real_app)  # API without a model: stub session with two fixed questions
    text = html_text(page)
    assert "Demo con respuestas simuladas" in text and "dos preguntas fijas" in text
    assert not page.chat_input(key="chat_in").disabled  # the stub does answer typed messages
    page.chat_input(key="chat_in").set_value("vivo en madrid con mis dos crios").run()
    chat = page.session_state["chat"]
    assert chat.question is not None and chat.question.n == 1

    page.button(key="opt_1_0").click().run()  # first option
    chat = page.session_state["chat"]
    assert chat.messages[-2]["role"] == "citizen" and chat.question.n == 2

    page.button(key=f"opt_2_{len(chat.question.options) - 1}").click().run()  # "No sé" -> report
    assert page.session_state["chat"].report is not None

    page.text_input(key="new_fact").set_value("Estoy inscrita como demandante de empleo")
    next(b for b in page.button if b.label == "Añadir").click().run()
    assert page.session_state["draft"].facts[-1].origin == "edited"
    next(b for b in page.button if b.label == "Volver a evaluar").click().run()
    assert not page.exception
    assert page.session_state["draft"] is None
    assert any(f.origin == "edited" for f in page.session_state["chat"].sheet.facts)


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
