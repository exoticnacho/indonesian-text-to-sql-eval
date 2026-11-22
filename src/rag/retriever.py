"""Retrieval atas data dictionary + dokumentasi. Metrik: recall@k."""

from __future__ import annotations

import re
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

ROOT = Path(__file__).resolve().parent.parent.parent
DICT_PATH = ROOT / "docs" / "data-dictionary.md"


def _chunks(text: str) -> list[str]:
    # Potong per paragraf / baris tabel
    chunks = []
    for block in text.split("\n\n"):
        block = block.strip()
        if len(block) > 40:
            chunks.append(block)
    return chunks


class Retriever:
    def __init__(self, corpus: list[str] | None = None):
        if corpus is None:
            text = DICT_PATH.read_text(encoding="utf-8") if DICT_PATH.exists() else ""
            corpus = _chunks(text)
        self.corpus = corpus
        self.vectorizer = TfidfVectorizer(lowercase=True, token_pattern=r"(?u)\b\w+\b")
        self.matrix = self.vectorizer.fit_transform(corpus) if corpus else None

    def retrieve(self, query: str, k: int = 5) -> list[str]:
        if not self.corpus or self.matrix is None:
            return []
        qv = self.vectorizer.transform([query])
        sims = cosine_similarity(qv, self.matrix)[0]
        order = sims.argsort()[::-1][:k]
        return [self.corpus[i] for i in order]

    def recall_at_k(self, queries: list[tuple[str, set[str]]], k: int = 5) -> float:
        """queries: list of (query, set of relevant keywords). Hit jika keyword muncul di salah satu chunk."""
        hits = 0
        for query, relevant in queries:
            retrieved = " ".join(self.retrieve(query, k)).lower()
            if any(kw.lower() in retrieved for kw in relevant):
                hits += 1
        return hits / len(queries) if queries else 0.0