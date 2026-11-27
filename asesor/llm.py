"""Client for the course's central inference service (Qwen3.8-27B-FP8 on vLLM).

The endpoint is OpenAI-compatible and reachable only from DGX sessions. Configuration comes
from the environment (see .env.example); nothing is hard-coded.

Every call goes through `LLM.chat`, so tokens, calls and seconds are counted in one place and
end up in `Session.usage` (interface 5) and the results rows (interface 9).

If W3/W4 build agents with LangChain (`ChatOpenAI` against the same base URL), keep counting
usage here, e.g. with a callback that feeds `UsageMeter.add`.
"""

from __future__ import annotations

import os
import time
from collections.abc import Callable
from dataclasses import dataclass, field

import httpx

from asesor.contracts import Usage


@dataclass
class UsageMeter:
    usage: Usage = field(default_factory=Usage)

    def add(self, tokens_in: int, tokens_out: int, seconds: float) -> None:
        self.usage = Usage(
            tokens_in=self.usage.tokens_in + tokens_in,
            tokens_out=self.usage.tokens_out + tokens_out,
            llm_calls=self.usage.llm_calls + 1,
            seconds=self.usage.seconds + seconds,
        )


@dataclass
class LLM:
    base_url: str = field(default_factory=lambda: os.environ.get("ASESOR_LLM_BASE_URL", ""))
    model: str = field(default_factory=lambda: os.environ.get("ASESOR_LLM_MODEL", "Qwen3.8-27B-FP8"))
    api_key: str = field(default_factory=lambda: os.environ.get("ASESOR_LLM_API_KEY", "EMPTY"))
    timeout: float = 120.0
    meter: UsageMeter = field(default_factory=UsageMeter)

    def chat(self, messages: list[dict], **params) -> str:
        """One chat completion. Extra params (temperature, tools, response_format...) pass through."""
        if not self.base_url:
            raise RuntimeError("ASESOR_LLM_BASE_URL is not set (see .env.example)")
        t0 = time.perf_counter()
        r = httpx.post(
            f"{self.base_url.rstrip('/')}/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}"},
            json={"model": self.model, "messages": messages, **params},
            timeout=self.timeout,
        )
        r.raise_for_status()
        body = r.json()
        u = body.get("usage") or {}
        self.meter.add(u.get("prompt_tokens", 0), u.get("completion_tokens", 0), time.perf_counter() - t0)
        return body["choices"][0]["message"]["content"] or ""

    def health(self) -> bool:
        if not self.base_url:
            return False
        try:
            return httpx.get(f"{self.base_url.rstrip('/')}/models", timeout=5).is_success
        except httpx.HTTPError:
            return False


@dataclass
class FakeLLM(LLM):
    """Offline stand-in for tests and stubs: answers with `reply(messages)`, counts usage."""

    reply: Callable[[list[dict]], str] = lambda messages: "{}"
    model: str = "fake"

    def chat(self, messages: list[dict], **params) -> str:
        out = self.reply(messages)
        self.meter.add(sum(len(m.get("content", "")) for m in messages) // 4, len(out) // 4, 0.0)
        return out

    def health(self) -> bool:
        return True
