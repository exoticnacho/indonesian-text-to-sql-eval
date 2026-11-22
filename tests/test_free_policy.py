"""Test kebijakan gratis: model berbayar harus ditolak."""

import pytest

from src.llm.free_policy import (
    PaidModelError,
    RequestBudget,
    is_free_model,
    require_free_model,
)


def test_gemini_diizinkan():
    assert is_free_model("gemini", "gemini-2.0-flash")


def test_ollama_diizinkan():
    assert is_free_model("ollama", "qwen2.5-coder:7b")


def test_openrouter_free_diizinkan():
    assert is_free_model("openrouter", "qwen/qwen-2.5-72b-instruct:free")


def test_openrouter_berbayar_ditolak():
    assert not is_free_model("openrouter", "openai/gpt-4o")


def test_require_menolak_model_berbayar(monkeypatch):
    monkeypatch.delenv("ALLOW_PAID", raising=False)
    with pytest.raises(PaidModelError):
        require_free_model("openrouter", "openai/gpt-4o")


def test_require_mengizinkan_model_gratis(monkeypatch):
    monkeypatch.delenv("ALLOW_PAID", raising=False)
    require_free_model("openrouter", "meta-llama/llama-3.3-70b-instruct:free")


def test_budget_berhenti_sebelum_melebihi():
    budget = RequestBudget(max_requests=2)
    budget.spend()
    budget.spend()
    assert budget.remaining == 0
    with pytest.raises(RuntimeError):
        budget.spend()
