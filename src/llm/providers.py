"""Abstraksi client LLM (Gemini, Groq, OpenRouter, Ollama)."""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from typing import Any

import requests
from dotenv import load_dotenv

from .free_policy import RequestBudget, require_free_model

load_dotenv()

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


@dataclass(frozen=True)
class ModelRef:
    provider: str
    model: str


DEFAULT_MODELS = {
    "gemini": ModelRef("gemini", "gemini-3.8-flash"),
    "groq": ModelRef("groq", "qwen/qwen3.8-27b"),
    "openrouter": ModelRef("openrouter", "qwen/qwen-2.5-72b-instruct:free"),
    "ollama": ModelRef("ollama", "qwen2.5-coder:7b"),
}


class LLMClient:
    def __init__(self, ref: ModelRef, budget: RequestBudget | None = None, temperature: float = 0.0):
        require_free_model(ref.provider, ref.model)
        self.ref = ref
        self.budget = budget or RequestBudget()
        self.temperature = temperature
        self.last_tokens: int = 0
        self.last_cost_usd: float = 0.0

    def complete(self, prompt: str) -> str:
        self.budget.spend()
        provider = self.ref.provider
        model = self.ref.model
        if provider == "gemini":
            return self._gemini(prompt, model)
        if provider == "groq":
            return self._openai_compat(prompt, model, "https://api.groq.com/openai/v1/chat/completions",
                                      os.getenv("GROQ_API_KEY", ""))
        if provider == "openrouter":
            return self._openai_compat(prompt, model, "https://openrouter.ai/api/v1/chat/completions",
                                      os.getenv("OPENROUTER_API_KEY", ""))
        if provider == "ollama":
            return self._openai_compat(prompt, model, "http://localhost:11434/v1/chat/completions", "ollama")
        raise ValueError(f"provider tidak dikenal: {provider}")

    def _gemini(self, prompt: str, model: str) -> str:
        key = os.getenv("GEMINI_API_KEY", "")
        url = GEMINI_URL.format(model=model)
        body = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": self.temperature},
        }
        # retry on 429
        for attempt in range(3):
            r = requests.post(url, params={"key": key}, json=body, timeout=60)
            if r.status_code == 429:
                time.sleep([30, 60, 120][attempt] if attempt < 3 else 120)
                continue
            r.raise_for_status()
            data = r.json()
            usage = data.get("usageMetadata", {})
            self.last_tokens = usage.get("totalTokenCount", 0)
            self.last_cost_usd = 0.0
            return data["candidates"][0]["content"]["parts"][0]["text"]
        raise RuntimeError("Gemini rate limit")

    def _openai_compat(self, prompt: str, model: str, url: str, key: str) -> str:
        headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
        body = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": self.temperature,
        }
        for attempt in range(3):
            r = requests.post(url, headers=headers, json=body, timeout=120)
            if r.status_code == 429:
                time.sleep([30, 60, 120][attempt] if attempt < 3 else 120)
                continue
            r.raise_for_status()
            data = r.json()
            usage = data.get("usage", {})
            self.last_tokens = usage.get("total_tokens", 0)
            self.last_cost_usd = float(usage.get("cost", 0) or 0)
            return data["choices"][0]["message"]["content"]
        raise RuntimeError(f"rate limit pada {url}")