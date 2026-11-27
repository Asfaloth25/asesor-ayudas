"""Backend registry (interface 7). Owner: W7.

The four backends are fixed in `web/backends.json` (team decision: no adding them from the UI).
For development only, `ASESOR_WEB_EXTRA_BACKEND=<url>` puts one more backend, named `local`,
first in the list (e.g. the skeleton API or `web/mock_backend.py` on localhost).
"""

from __future__ import annotations

import json
import os
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from web.client import BackendClient

WEB = Path(__file__).resolve().parent
BACKENDS_FILE = WEB / "backends.json"


@dataclass(frozen=True)
class Backend:
    name: str
    owner: str
    url: str

    @property
    def configured(self) -> bool:
        return self.url.startswith(("http://", "https://")) and "PENDIENTE" not in self.url


def load_backends(path: Path | None = None, extra_url: str | None = None) -> list[Backend]:
    path = path or Path(os.environ.get("ASESOR_WEB_BACKENDS_FILE", BACKENDS_FILE))
    extra_url = extra_url if extra_url is not None else os.environ.get("ASESOR_WEB_EXTRA_BACKEND", "")
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raw = []
    backends = [
        Backend(name=str(b["name"]), owner=str(b.get("owner", "")), url=str(b["url"]))
        for b in raw
        if isinstance(b, dict) and "name" in b and "url" in b
    ]
    if extra_url:
        backends.insert(0, Backend(name="local", owner="desarrollo", url=extra_url))
    return backends


def poll(backends: list[Backend], client_for=BackendClient) -> dict[str, dict]:
    """name -> /health body (status "down" if unconfigured or not answering), in parallel."""

    def one(b: Backend) -> tuple[str, dict]:
        return b.name, client_for(b.url).health() if b.configured else {"status": "down"}

    if not backends:
        return {}
    with ThreadPoolExecutor(max_workers=len(backends)) as pool:
        return dict(pool.map(one, backends))


def label(b: Backend, health: dict) -> str:
    """Dropdown text: name · owner · model · arch · commit (design 4b)."""
    parts = [b.name, b.owner or health.get("owner", "")]
    if health.get("model"):
        parts.append(str(health["model"]))
    if health.get("archs"):
        parts.append("/".join(health["archs"]))
    if health.get("commit"):
        parts.append(str(health["commit"]))
    return " · ".join(p for p in parts if p)
