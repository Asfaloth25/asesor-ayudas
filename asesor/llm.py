"""Client for the course's central inference service (Qwen3.8-27B-FP8 on vLLM).

The endpoint is OpenAI-compatible and reachable only from DGX sessions. Configuration comes
from the environment (see .env.example); nothing is hard-coded.

Every call goes through `LLM.chat`, so tokens, calls and seconds are counted in one place and
end up in `Session.usage` (interface 5) and the results rows (interface 9). `chat_json` adds
JSON extraction and validation with one repair retry, which is what the agents use.
"""

from __future__ import annotations

import json
import os
import re
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field

import httpx
from pydantic import BaseModel, ValidationError

from asesor.contracts import Usage

_THINK = re.compile(r"<think>.*?</think>", re.DOTALL)


@dataclass
class UsageMeter:
    usage: Usage = field(default_factory=Usage)
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def add(self, tokens_in: int, tokens_out: int, seconds: float) -> None:
        with self._lock:
            self.usage = Usage(
                tokens_in=self.usage.tokens_in + tokens_in,
                tokens_out=self.usage.tokens_out + tokens_out,
                llm_calls=self.usage.llm_calls + 1,
                seconds=self.usage.seconds + seconds,
            )


def extract_json(text: str) -> dict:
    """Parse the first JSON object in a model reply (drops <think> blocks and ``` fences)."""
    text = _THINK.sub("", text).strip()
    if "```" in text:
        m = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
        if m:
            text = m.group(1)
    start = text.find("{")
    if start < 0:
        raise ValueError("no JSON object in reply")
    obj, _ = json.JSONDecoder().raw_decode(text[start:])
    if not isinstance(obj, dict):
        raise ValueError("reply JSON is not an object")
    return obj


def load_dotenv(path: str = ".env") -> None:
    """Load KEY=VALUE lines from .env into os.environ without overriding what is already set."""
    try:
        lines = open(path, encoding="utf-8").read().splitlines()
    except OSError:
        return
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def _base_url() -> str:
    return os.environ.get("ASESOR_LLM_BASE_URL") or os.environ.get("VLLM_BASE_URL") or ""


def _api_key() -> str:
    """Each key only goes with its own URL: VLLM_API_KEY never travels to ASESOR_LLM_BASE_URL."""
    if os.environ.get("ASESOR_LLM_BASE_URL"):
        return os.environ.get("ASESOR_LLM_API_KEY") or "EMPTY"
    return os.environ.get("VLLM_API_KEY") or "EMPTY"


def _env_bool(name: str, default: bool) -> bool:
    return os.environ.get(name, str(default)).strip().lower() in ("1", "true", "yes")


@dataclass
class LLM:
    # ASESOR_LLM_* first; VLLM_* is what the course walkthrough uses for the central service.
    base_url: str = field(default_factory=lambda: _base_url())
    model: str = field(
        default_factory=lambda: (
            os.environ.get("ASESOR_LLM_MODEL") or os.environ.get("VLLM_MODEL") or "qwen3.8-27b-fp8"
        )
    )
    api_key: str = field(default_factory=lambda: _api_key())
    # Qwen3 "thinking" is slow and long; off by default (ASESOR_LLM_THINKING=1 to enable).
    thinking: bool = field(default_factory=lambda: _env_bool("ASESOR_LLM_THINKING", False))
    timeout: float = field(default_factory=lambda: float(os.environ.get("ASESOR_LLM_TIMEOUT", "180")))
    retries: int = 4
    meter: UsageMeter = field(default_factory=UsageMeter)

    def chat(self, messages: list[dict], **params) -> str:
        """One chat completion. Extra params (temperature, response_format...) pass through.

        Transient failures (timeouts, 429, 5xx) are retried with backoff, which matters for
        long unattended runs against the shared service.
        """
        if not self.base_url:
            raise RuntimeError("ASESOR_LLM_BASE_URL is not set (see .env.example)")
        payload = {"model": self.model, "messages": messages, **params}
        if not self.thinking:
            payload.setdefault("chat_template_kwargs", {"enable_thinking": False})
        last: Exception | None = None
        for attempt in range(self.retries + 1):
            t0 = time.perf_counter()
            try:
                r = httpx.post(
                    f"{self.base_url.rstrip('/')}/chat/completions",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json=payload,
                    timeout=self.timeout,
                )
                if r.status_code == 429 or r.status_code >= 500:
                    raise httpx.HTTPStatusError(f"HTTP {r.status_code}", request=r.request, response=r)
                r.raise_for_status()
                body = r.json()
                u = body.get("usage") or {}
                self.meter.add(
                    u.get("prompt_tokens", 0), u.get("completion_tokens", 0), time.perf_counter() - t0
                )
                return body["choices"][0]["message"]["content"] or ""
            except (httpx.TransportError, httpx.HTTPStatusError) as e:
                status = getattr(getattr(e, "response", None), "status_code", None)
                if status is not None and status < 500 and status != 429:
                    raise
                last = e
                time.sleep(min(60, 2 ** (attempt + 1)))
        raise RuntimeError(f"LLM failed after {self.retries + 1} attempts: {last}")

    def chat_json(self, messages: list[dict], schema: type[BaseModel], **params) -> BaseModel:
        """Chat, parse the JSON reply into `schema`; on a bad reply ask once to fix it."""
        params.setdefault("temperature", 0.0)
        params.setdefault("response_format", {"type": "json_object"})
        reply = self.chat(messages, **params)
        try:
            return schema.model_validate(extract_json(reply))
        except (ValueError, ValidationError) as e:
            fix = messages + [
                {"role": "assistant", "content": reply},
                {
                    "role": "user",
                    "content": f"Tu respuesta no es válida ({str(e)[:300]}). "
                    "Responde SOLO con el objeto JSON corregido, sin texto adicional.",
                },
            ]
            return schema.model_validate(extract_json(self.chat(fix, **params)))

    def health(self) -> bool:
        if not self.base_url:
            return False
        try:
            return httpx.get(
                f"{self.base_url.rstrip('/')}/models",
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=5,
            ).is_success
        except httpx.HTTPError:
            return False


@dataclass
class FakeLLM(LLM):
    """Offline stand-in for tests: answers with `reply(messages)`, counts usage."""

    reply: Callable[[list[dict]], str] = lambda messages: "{}"
    model: str = "fake"
    base_url: str = "fake://"

    def chat(self, messages: list[dict], **params) -> str:
        out = self.reply(messages)
        self.meter.add(sum(len(m.get("content", "")) for m in messages) // 4, len(out) // 4, 0.0)
        return out

    def health(self) -> bool:
        return True


def llm_from_env() -> LLM | None:
    """Real client when ASESOR_LLM_BASE_URL (or VLLM_BASE_URL) is set, else None (offline stub)."""
    return LLM() if _base_url() else None
