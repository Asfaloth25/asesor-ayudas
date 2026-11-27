"""LLM endpoint from the environment: ASESOR_LLM_* first, VLLM_* (course walkthrough) as fallback."""

from __future__ import annotations

from asesor.llm import LLM, llm_from_env


def clear(monkeypatch):
    for prefix in ("ASESOR_LLM_", "VLLM_"):
        for k in ("BASE_URL", "API_KEY", "MODEL"):
            monkeypatch.delenv(prefix + k, raising=False)


def test_no_endpoint_means_offline(monkeypatch):
    clear(monkeypatch)
    assert llm_from_env() is None


def test_vllm_variables_are_a_fallback(monkeypatch):
    clear(monkeypatch)
    monkeypatch.setenv("VLLM_BASE_URL", "http://central:8000/v1")
    monkeypatch.setenv("VLLM_API_KEY", "k-vllm")
    monkeypatch.setenv("VLLM_MODEL", "Qwen-X")
    llm = LLM()
    assert (llm.base_url, llm.api_key, llm.model) == ("http://central:8000/v1", "k-vllm", "Qwen-X")


def test_a_key_never_travels_to_the_other_endpoint(monkeypatch):
    clear(monkeypatch)
    monkeypatch.setenv("ASESOR_LLM_BASE_URL", "http://mine:9000/v1")
    monkeypatch.setenv("VLLM_API_KEY", "k-vllm")
    llm = LLM()
    assert llm.base_url == "http://mine:9000/v1" and llm.api_key == "EMPTY"
