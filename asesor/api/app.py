"""HTTP API (interfaces 6 and 7). Owner: W6.

Run locally:  uv run uvicorn asesor.api.app:app --port 8000

- Sessions live in memory only and are dropped after ASESOR_SESSION_IDLE_MIN minutes idle.
- /simulate runs the whole interview with the simulated citizen (eval.citizen): it answers
  every question from the persona's hidden profile, so a preset shows the real system end to
  end. The citizen uses its own LLM client, so its tokens are not the system's cost.
- /health is honest: "down" if the model does not answer, `demo: true` when no model is
  configured (stub answers), and `catalog` with the number of grants in use.
- Limits for the shared endpoint. Behind the web (Streamlit) every visitor arrives from the
  same IP, so limits are per session, not per IP: at most ASESOR_MAX_SESSIONS live sessions,
  one stream at a time per session (409 otherwise) and messages up to ASESOR_MAX_MESSAGE_CHARS.
- Logs: uvicorn's access log has paths only; message text is never logged here.
"""

from __future__ import annotations

import json
import os
import subprocess
import threading
import time
import uuid
from collections.abc import Iterator
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from asesor.agents.session import Session, new_session
from asesor.contracts import Arch, ErrorEvent, Event, FactSheet, MessageEvent, Persona, QuestionEvent
from asesor.grants import load_grants
from asesor.llm import LLM, llm_from_env
from eval.citizen import SimulatedCitizen

ROOT = Path(__file__).resolve().parents[2]
PERSONAS_DIR = ROOT / "data" / "personas"
IDLE_SECONDS = int(os.environ.get("ASESOR_SESSION_IDLE_MIN", "30")) * 60
MAX_SESSIONS = int(os.environ.get("ASESOR_MAX_SESSIONS", "100"))
MAX_MESSAGE_CHARS = int(os.environ.get("ASESOR_MAX_MESSAGE_CHARS", "2000"))
MAX_FACTS = 60  # an interview of 10 questions produces far fewer
MAX_SHEET_CHARS = 8000
MAX_TURNS = 20  # citizen messages per session: 10 questions max plus corrections
EVICT_GRACE = 5 * 60  # a session quiet this long may be dropped when the registry is full
HEALTH_TTL = 15.0  # seconds; the web polls every backend every 30 s

app = FastAPI(title="Asesor de ayudas")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o for o in os.environ.get("ASESOR_CORS_ORIGINS", "*").split(",") if o],
    allow_methods=["GET", "POST", "PUT"],
    allow_headers=["Content-Type", "ngrok-skip-browser-warning"],
)

STREAM_STALE = 15 * 60  # a stream mark older than this is treated as dead (client gone early)

_sessions: dict[str, tuple[Session, float]] = {}
_busy: dict[str, float] = {}  # session id -> when its current stream started
_health_cache: dict[str, tuple[float, bool]] = {}
_registry_lock = threading.Lock()


def _commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
        ).strip()
    except Exception:
        return "unknown"


def _streaming(sid: str, now: float) -> bool:
    started = _busy.get(sid)
    return started is not None and now - started < STREAM_STALE


def _drop_idle() -> None:
    now = time.monotonic()
    for sid in [s for s, (_, t) in _sessions.items() if now - t > IDLE_SECONDS]:
        if not _streaming(sid, now):  # never drop a session that is answering
            _sessions.pop(sid, None)
            _busy.pop(sid, None)


def _evict_one() -> bool:
    """Make room under the cap: drop the least recently used session that is not answering,
    preferring sessions that never received a message (abandoned or hoarded ones)."""
    now = time.monotonic()
    # Only sessions nobody is using: never answered, or quiet for EVICT_GRACE seconds. A live
    # conversation is never dropped to make room for a newcomer (then the newcomer gets 503).
    idle = [
        (sid, t, s)
        for sid, (s, t) in _sessions.items()
        if not _streaming(sid, now) and (not s.transcript or now - t > EVICT_GRACE)
    ]
    if not idle:
        return False
    sid, _, _ = min(idle, key=lambda x: (bool(x[2].transcript), x[1]))
    _sessions.pop(sid, None)
    _busy.pop(sid, None)
    return True


def _check_session_size(session: Session) -> None:
    """The whole history goes into every prompt: cap turns and total size per session."""
    citizen_turns = sum(1 for t in session.transcript if t.get("role") == "citizen")
    if citizen_turns >= MAX_TURNS:
        raise HTTPException(413, "this conversation is too long; start a new one")
    total = sum(len(t.get("text", "")) for t in session.transcript) + sum(
        len(f.text) for f in session.sheet.facts
    )
    if total > MAX_SHEET_CHARS * 2 or len(session.sheet.facts) > MAX_FACTS:
        raise HTTPException(413, "this conversation is too long; start a new one")


def _get(session_id: str) -> Session:
    with _registry_lock:
        _drop_idle()
        if session_id not in _sessions:
            raise HTTPException(404, "session not found")
        session, _ = _sessions[session_id]
        _sessions[session_id] = (session, time.monotonic())
        return session


def _claim(session_id: str) -> bool:
    """Mark the session as streaming; False if another stream is already running."""
    with _registry_lock:
        now = time.monotonic()
        if _streaming(session_id, now):
            return False
        _busy[session_id] = now
        return True


def _release(session_id: str) -> None:
    with _registry_lock:
        _busy.pop(session_id, None)


def _sse(session_id: str, events: Iterator[Event]) -> StreamingResponse:
    """Stream events, one stream per session at a time (409 otherwise).

    The mark is released when the stream ends or the client disconnects mid-stream. If the client
    leaves before the stream even starts, the mark goes stale after STREAM_STALE seconds.
    """
    if not _claim(session_id):
        raise HTTPException(409, "this session is already answering; wait for it to finish")

    def gen():
        try:
            for e in events:
                yield f"data: {e.model_dump_json()}\n\n"
        except Exception:
            err = ErrorEvent(code="internal", message="Ha ocurrido un error. Inténtalo de nuevo.")
            yield f"data: {err.model_dump_json()}\n\n"
        finally:
            _release(session_id)  # also on client disconnect (GeneratorExit)

    return StreamingResponse(gen(), media_type="text/event-stream")


def _personas() -> dict[str, Persona]:
    out = {}
    for p in sorted(PERSONAS_DIR.glob("*.json")):
        persona = Persona.model_validate(json.loads(p.read_text(encoding="utf-8")))
        out[persona.id] = persona
    return out


def _model_up(llm: LLM) -> bool:
    now = time.monotonic()
    hit = _health_cache.get(llm.base_url)
    if hit and now - hit[0] < HEALTH_TTL:
        return hit[1]
    up = llm.health()
    _health_cache[llm.base_url] = (now, up)
    return up


def _catalog(live: bool) -> dict:
    """Grants a new session would use (same rule as Session: reviewed only, unless overridden)."""
    include_all = not live or os.environ.get("ASESOR_INCLUDE_UNREVIEWED") == "1"
    grants = load_grants(only_reviewed=not include_all)
    return {"grants": len(grants), "reviewed": sum(g.reviewed for g in grants)}


class NewSession(BaseModel):
    arch: Arch = "multi"
    budget: int = 10
    # Rebuild a session the server lost (restart, idle timeout): the web keeps the facts.
    facts: FactSheet | None = None
    questions_asked: int = 0


class Message(BaseModel):
    text: str


class Simulate(BaseModel):
    persona_id: str


@app.get("/health")
def health() -> dict:
    llm = llm_from_env()
    model = llm.model if llm else LLM().model
    up = True if llm is None else _model_up(llm)
    return {
        "status": "ok" if up else "down",
        "owner": os.environ.get("ASESOR_OWNER", "unknown"),
        "model": model,
        "archs": ["multi", "single"],
        "commit": _commit(),
        "demo": llm is None,  # no model configured: deterministic stub answers
        "catalog": _catalog(live=llm is not None),
    }


@app.post("/session")
def create_session(body: NewSession) -> dict:
    with _registry_lock:
        _drop_idle()
        if len(_sessions) >= MAX_SESSIONS and not _evict_one():
            raise HTTPException(503, "too many open sessions; try again in a few minutes")
        sid = uuid.uuid4().hex
        session = new_session(arch=body.arch, budget=max(0, min(body.budget, 10)))
        if body.facts is not None:
            _check_sheet(body.facts)
            session.sheet = body.facts
            session.questions_asked = max(0, min(body.questions_asked, session.budget))
        _sessions[sid] = (session, time.monotonic())
    return {"session_id": sid}


def _check_length(text: str) -> None:
    if len(text) > MAX_MESSAGE_CHARS:
        raise HTTPException(413, f"message longer than {MAX_MESSAGE_CHARS} characters")


def _check_sheet(sheet: FactSheet) -> None:
    """An edited fact sheet goes whole into every assessor prompt: cap it as a whole."""
    if len(sheet.facts) > MAX_FACTS:
        raise HTTPException(413, f"more than {MAX_FACTS} facts")
    total = len(sheet.municipality or "") + sum(len(f.id) + len(f.text) for f in sheet.facts)
    if len(sheet.municipality or "") > 100 or total > MAX_SHEET_CHARS:
        raise HTTPException(413, f"fact sheet longer than {MAX_SHEET_CHARS} characters")


@app.post("/session/{session_id}/message")
def message(session_id: str, body: Message) -> StreamingResponse:
    _check_length(body.text)
    session = _get(session_id)
    _check_session_size(session)
    return _sse(session_id, session.send(body.text))


@app.post("/session/{session_id}/simulate")
def simulate(session_id: str, body: Simulate) -> StreamingResponse:
    """The simulated citizen tells its story and answers every question until the report.

    "Tomar el control" = the client stops reading this stream (the server stops at the next
    event) and continues with /message.
    """
    session = _get(session_id)
    persona = _personas().get(body.persona_id)
    if persona is None:
        raise HTTPException(404, "persona not found")
    citizen = SimulatedCitizen(persona, llm_from_env())

    def events() -> Iterator[Event]:
        text = persona.narrative
        for _ in range(session.budget + 3):  # the session ends with a report; this is a guard
            yield MessageEvent(role="citizen", text=text, id=uuid.uuid4().hex)
            question: QuestionEvent | None = None
            for e in session.send(text):
                yield e
                if isinstance(e, QuestionEvent):
                    question = e
            if question is None:
                return
            text = citizen.answer(question.text, question.options)

    return _sse(session_id, events())


@app.put("/session/{session_id}/facts")
def facts(session_id: str, sheet: FactSheet) -> StreamingResponse:
    _check_sheet(sheet)
    return _sse(session_id, _get(session_id).edit_facts(sheet))


@app.get("/presets")
def presets() -> list[dict]:
    return [{"persona_id": p.id, "label": p.preset_label} for p in _personas().values() if p.preset_label]
