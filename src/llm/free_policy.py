"""Kebijakan biaya: hanya model gratis yang boleh dipanggil.

Dua lapis pertahanan:
1. allowlist provider/model  -> menolak model berbayar
2. batas request per run     -> menghentikan evaluasi sebelum kuota/biaya membengkak

Set ALLOW_PAID=true HANYA kalau memang sengaja mau mengeluarkan uang.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field

FREE_PROVIDERS = {"gemini", "groq", "ollama"}  # free tier atau model lokal
OPENROUTER_FREE_SUFFIX = ":free"
DEFAULT_MAX_REQUESTS = 500


class PaidModelError(RuntimeError):
    """Dilempar saat kode mencoba memakai model berbayar."""


def is_free_model(provider: str, model: str) -> bool:
    """True kalau kombinasi provider/model dijamin tidak menagih biaya."""
    p = provider.strip().lower()
    m = model.strip()
    if p in FREE_PROVIDERS:
        return True
    if p == "openrouter":
        return m.endswith(OPENROUTER_FREE_SUFFIX)
    return False


def require_free_model(provider: str, model: str) -> None:
    """Hentikan eksekusi kalau model tidak termasuk daftar gratis."""
    if os.getenv("ALLOW_PAID", "false").strip().lower() == "true":
        return
    if not is_free_model(provider, model):
        raise PaidModelError(
            f"Model '{provider}/{model}' tidak termasuk daftar gratis. "
            f"Pakai model berakhiran '{OPENROUTER_FREE_SUFFIX}' atau provider "
            f"{sorted(FREE_PROVIDERS)}. Jangan set ALLOW_PAID=true."
        )


@dataclass
class RequestBudget:
    """Batas jumlah panggilan LLM dalam satu run evaluasi."""

    max_requests: int = field(
        default_factory=lambda: int(os.getenv("MAX_LLM_REQUESTS", DEFAULT_MAX_REQUESTS))
    )
    used: int = 0

    def spend(self, n: int = 1) -> None:
        if self.used + n > self.max_requests:
            raise RuntimeError(
                f"Batas request tercapai ({self.max_requests}). "
                "Evaluasi dihentikan agar tetap gratis. Sisa: "
                f"{self.remaining}."
            )
        self.used += n

    @property
    def remaining(self) -> int:
        return self.max_requests - self.used
