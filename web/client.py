"""HTTP client for one agent backend (interfaces 6 and 7). Owner: W7.

The web never imports the agent: it only speaks the HTTP API, so it can run off the DGX
(raspi or a free host) and talk to any of the backends in `web/backends.json`.
Network failures never raise into the page; they come back as an `ErrorEvent` in Spanish.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Iterator

import httpx
from pydantic import TypeAdapter, ValidationError

from asesor.contracts import Arch, ErrorEvent, Event, FactSheet

EVENT: TypeAdapter[Event] = TypeAdapter(Event)
# ngrok's free domains show an HTML interstitial to browsers unless this header is sent.
HEADERS = {"ngrok-skip-browser-warning": "1"}
# The agent can think for a while between events (parallel assessors), so reads wait long.
STREAM_TIMEOUT = httpx.Timeout(10.0, read=600.0)

UNREACHABLE = "No se puede contactar con el asesor. Inténtalo de nuevo en unos minutos."
SESSION_LOST = "La conversación ha caducado. Empieza de nuevo."


def parse_sse(lines: Iterable[str]) -> Iterator[Event]:
    """`data:` lines -> contract events. Lines that are not valid events are skipped."""
    for line in lines:
        if not line.startswith("data:"):
            continue
        data = line[len("data:") :].strip()
        if not data:
            continue
        try:
            yield EVENT.validate_python(json.loads(data))
        except (json.JSONDecodeError, ValidationError):
            continue  # an event type this web does not know yet: ignore, do not break the chat


class BackendClient:
    def __init__(self, url: str, http: httpx.Client | None = None):
        self.url = url.rstrip("/")
        self.http = http or httpx.Client(base_url=self.url, timeout=STREAM_TIMEOUT)

    # -- plain calls --------------------------------------------------------------------

    def health(self) -> dict:
        """The backend's /health body, or {"status": "down"} if it does not answer."""
        try:
            r = self.http.get("/health", headers=HEADERS, timeout=5.0)
            r.raise_for_status()
            body = r.json()
            return body if isinstance(body, dict) and "status" in body else {"status": "down"}
        except (httpx.HTTPError, ValueError):
            return {"status": "down"}

    def presets(self) -> list[dict]:
        try:
            r = self.http.get("/presets", headers=HEADERS, timeout=10.0)
            r.raise_for_status()
            return [p for p in r.json() if isinstance(p, dict) and {"persona_id", "label"} <= set(p)]
        except (httpx.HTTPError, ValueError):
            return []

    def new_session(
        self, arch: Arch = "multi", budget: int = 10, facts: FactSheet | None = None, asked: int = 0
    ) -> str | None:
        """A new session; with `facts`, one rebuilt from what the visitor already told us."""
        body: dict = {"arch": arch, "budget": budget}
        if facts is not None:
            body |= {"facts": facts.model_dump(mode="json"), "questions_asked": asked}
        try:
            r = self.http.post("/session", json=body, headers=HEADERS, timeout=15.0)
            r.raise_for_status()
            return r.json()["session_id"]
        except (httpx.HTTPError, ValueError, KeyError):
            return None

    # -- streams (SSE) ------------------------------------------------------------------

    def send(self, session_id: str, text: str) -> Iterator[Event]:
        return self._stream("POST", f"/session/{session_id}/message", {"text": text})

    def simulate(self, session_id: str, persona_id: str) -> Iterator[Event]:
        return self._stream("POST", f"/session/{session_id}/simulate", {"persona_id": persona_id})

    def edit_facts(self, session_id: str, sheet: FactSheet) -> Iterator[Event]:
        return self._stream("PUT", f"/session/{session_id}/facts", sheet.model_dump(mode="json"))

    def _stream(self, method: str, path: str, body: dict) -> Iterator[Event]:
        try:
            with self.http.stream(method, path, json=body, headers=HEADERS, timeout=STREAM_TIMEOUT) as r:
                if r.status_code == 404:
                    yield ErrorEvent(code="session_lost", message=SESSION_LOST)
                    return
                r.raise_for_status()
                yield from parse_sse(r.iter_lines())
        except httpx.HTTPError:
            yield ErrorEvent(code="unreachable", message=UNREACHABLE)
