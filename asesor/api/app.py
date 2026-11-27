"""HTTP API (interfaces 6 and 7). Owner: W6.

Run locally:  uv run uvicorn asesor.api.app:app --port 8000
Sessions live in memory only and are dropped after ASESOR_SESSION_IDLE_MIN minutes idle.
To do (W6): rate limit per visitor, logs without PII, real model check in /health.
"""

from __future__ import annotations

import json
import os
import subprocess
import time
import uuid
from collections.abc import Iterator
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from asesor.agents.session import Session, new_session
from asesor.contracts import Arch, ErrorEvent, Event, FactSheet, MessageEvent, Persona
from asesor.llm import LLM

ROOT = Path(__file__).resolve().parents[2]
PERSONAS_DIR = ROOT / "data" / "personas"
IDLE_SECONDS = int(os.environ.get("ASESOR_SESSION_IDLE_MIN", "30")) * 60

app = FastAPI(title="Asesor de ayudas")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o for o in os.environ.get("ASESOR_CORS_ORIGINS", "*").split(",") if o],
    allow_methods=["GET", "POST", "PUT"],
    allow_headers=["Content-Type", "ngrok-skip-browser-warning"],
)

_sessions: dict[str, tuple[Session, float]] = {}


def _commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
        ).strip()
    except Exception:
        return "unknown"


def _get(session_id: str) -> Session:
    now = time.monotonic()
    for sid in [s for s, (_, t) in _sessions.items() if now - t > IDLE_SECONDS]:
        del _sessions[sid]
    if session_id not in _sessions:
        raise HTTPException(404, "session not found")
    session, _ = _sessions[session_id]
    _sessions[session_id] = (session, now)
    return session


def _sse(events: Iterator[Event]) -> StreamingResponse:
    def gen():
        try:
            for e in events:
                yield f"data: {e.model_dump_json()}\n\n"
        except Exception:
            err = ErrorEvent(code="internal", message="Ha ocurrido un error. Inténtalo de nuevo.")
            yield f"data: {err.model_dump_json()}\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream")


def _personas() -> dict[str, Persona]:
    out = {}
    for p in sorted(PERSONAS_DIR.glob("*.json")):
        persona = Persona.model_validate(json.loads(p.read_text(encoding="utf-8")))
        out[persona.id] = persona
    return out


class NewSession(BaseModel):
    arch: Arch = "multi"
    budget: int = 10


class Message(BaseModel):
    text: str


class Simulate(BaseModel):
    persona_id: str


@app.get("/health")
def health() -> dict:
    llm = LLM()
    return {
        "status": "ok",  # To do (W6): "down" when llm.health() fails, once the endpoint is configured
        "owner": os.environ.get("ASESOR_OWNER", "unknown"),
        "model": llm.model,
        "archs": ["multi", "single"],
        "commit": _commit(),
    }


@app.post("/session")
def create_session(body: NewSession) -> dict:
    sid = uuid.uuid4().hex
    _sessions[sid] = (new_session(arch=body.arch, budget=body.budget), time.monotonic())
    return {"session_id": sid}


@app.post("/session/{session_id}/message")
def message(session_id: str, body: Message) -> StreamingResponse:
    return _sse(_get(session_id).send(body.text))


@app.post("/session/{session_id}/simulate")
def simulate(session_id: str, body: Simulate) -> StreamingResponse:
    """STUB: the simulated citizen only sends the persona's opening narrative.
    To do (W5/W6): simulated-citizen agent that keeps answering the questions."""
    session = _get(session_id)
    persona = _personas().get(body.persona_id)
    if persona is None:
        raise HTTPException(404, "persona not found")

    def events() -> Iterator[Event]:
        yield MessageEvent(role="citizen", text=persona.narrative, id=uuid.uuid4().hex)
        yield from session.send(persona.narrative)

    return _sse(events())


@app.put("/session/{session_id}/facts")
def facts(session_id: str, sheet: FactSheet) -> StreamingResponse:
    return _sse(_get(session_id).edit_facts(sheet))


@app.get("/presets")
def presets() -> list[dict]:
    return [{"persona_id": p.id, "label": p.preset_label} for p in _personas().values() if p.preset_label]
