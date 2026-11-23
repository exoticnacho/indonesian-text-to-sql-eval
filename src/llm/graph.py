"""LangGraph: schema_linking -> retrieve_examples -> generate -> execute -> repair."""

from __future__ import annotations

import os
import re
from typing import TypedDict

from langgraph.graph import StateGraph, END

from src.baseline.template_matcher import match as template_match
from src.guardrails.validator import validate
from src.llm.cache import get as cache_get, put as cache_put
from src.llm.providers import LLMClient, ModelRef
from src.llm.repair import build_repair_prompt
from src.rag.retriever import Retriever


class State(TypedDict, total=False):
    question: str
    schema_context: str
    examples: list
    sql: str
    result: list
    error: str
    attempts: int
    final_sql: str
    status: str
    _tokens: int
    _cost: float


SCHEMA_TEXT = """
Tabel: provinsi(provinsi_id, nama)
kota(kota_id, nama, provinsi_id)
sekolah(sekolah_id, nama, kota_id, jenjang, tahun_berdiri, akreditasi)
guru(guru_id, nama, sekolah_id, mata_pelajaran, pendidikan, tahun_masuk)
siswa(siswa_id, nama, sekolah_id, kelas, jenis_kelamin, tanggal_lahir, tahun_masuk)
mata_pelajaran(mapel_id, nama, kelompok)
nilai(nilai_id, siswa_id, mapel_id, semester, tahun_ajaran, nilai, kkm)
""".strip()

# Lazy LLM client
_client = None


def _client_instance():
    global _client
    if _client is None:
        provider = os.getenv("LLM_PROVIDER", "groq").lower()
        model = os.getenv("LLM_MODEL", "llama-3.3-70b-versatile")
        from src.llm.providers import ModelRef

        _client = LLMClient(ModelRef(provider, model))
    return _client


def _extract_sql(text: str) -> str:
    text = text.strip()
    # hapus fence markdown
    if "```" in text:
        parts = text.split("```")
        for part in parts:
            if "select" in part.lower() or "with" in part.lower():
                text = part
                break
    # ambil baris pertama yang mengandung SELECT/WITH
    for line in text.splitlines():
        if re.search(r"\b(select|with)\b", line, re.IGNORECASE):
            return line.strip().rstrip(";")
    return text.split(";")[0].strip()


def schema_linking(state: State) -> State:
    if os.getenv("ABLATE_NO_SCHEMA", "false").lower() == "true":
        # tanpa schema linking: kirim hanya nama tabel
        state["schema_context"] = "Tabel: provinsi, kota, sekolah, guru, siswa, mata_pelajaran, nilai"
        return state
    state["schema_context"] = SCHEMA_TEXT
    return state


def retrieve_examples(state: State) -> State:
    if os.getenv("ABLATE_NO_FEWSHOT", "false").lower() == "true":
        state["examples"] = []
        return state
    # Few-shot dari golden set latih (jika ada)
    state["examples"] = []
    try:
        import csv
        from pathlib import Path

        path = Path(__file__).resolve().parent.parent.parent / "data" / "golden" / "golden_set.csv"
        if path.exists():
            rows = list(csv.DictReader(path.open(encoding="utf-8")))
            # ambil 3 contoh acak yang bukan adversarial
            import random

            candidates = [r for r in rows if r["difficulty"] != "adversarial"][:3]
            state["examples"] = candidates
    except Exception:  # noqa: BLE001
        state["examples"] = []
    return state


def generate(state: State) -> State:
    question = state["question"]
    cached = cache_get(question, str(_client_instance().ref), 0.0)
    if cached is not None:
        state["sql"] = cached.get("sql", "")
        state["_tokens"] = cached.get("tokens", 0)
        state["_cost"] = cached.get("cost", 0.0)
        return state

    examples_text = ""
    for ex in state.get("examples", []):
        examples_text += f"Q: {ex['question']}\nSQL: {ex['gold_sql']}\n\n"

    prompt = f"""Kamu adalah asisten yang mengubah pertanyaan bahasa Indonesia menjadi SQL PostgreSQL.

Skema database:
{state['schema_context']}

Contoh:
{examples_text}

Aturan:
- Hanya SELECT.
- Gunakan nama tabel/kolom persis seperti skema.
- Kembalikan HANYA SQL, tanpa penjelasan.

Pertanyaan: {question}
SQL:"""
    client = _client_instance()
    client.last_tokens = 0
    client.last_cost_usd = 0.0
    try:
        raw = client.complete(prompt)
        sql = _extract_sql(raw)
    except Exception as e:  # noqa: BLE001
        sql = ""
        state["error"] = str(e)
    state["sql"] = sql
    state["_tokens"] = client.last_tokens
    state["_cost"] = client.last_cost_usd
    if sql:
        cache_put(
            question,
            str(client.ref),
            {"sql": sql, "tokens": client.last_tokens, "cost": client.last_cost_usd},
            0.0,
        )
    return state


def execute(state: State) -> State:
    sql = state.get("sql", "")
    if not sql:
        state["error"] = state.get("error", "SQL kosong")
        state["status"] = "error"
        return state
    safe, validated = validate(sql)
    if not safe:
        state["error"] = validated
        state["status"] = "rejected"
        return state
    state["sql"] = validated
    try:
        from sqlalchemy import text

        from src.config import with_timeout

        engine = _get_engine()
        with engine.connect() as conn:
            with_timeout(conn)
            rows = conn.execute(text(validated)).fetchall()
            state["result"] = [dict(r._mapping) for r in rows[:50]]
            state["error"] = ""
            state["status"] = "ok"
    except Exception as e:  # noqa: BLE001
        state["error"] = str(e)
        state["status"] = "error"
    return state


def repair(state: State) -> State:
    if state.get("status") in ("ok", "rejected"):
        return state
    attempts = state.get("attempts", 0)
    if attempts >= 2:
        state["status"] = "failed"
        return state
    prompt = build_repair_prompt(state["question"], state.get("sql", ""), state.get("error", ""))
    client = _client_instance()
    client.last_tokens = 0
    client.last_cost_usd = 0.0
    try:
        raw = client.complete(prompt)
        new_sql = _extract_sql(raw)
        state["sql"] = new_sql
        state["attempts"] = attempts + 1
        state["_tokens"] = state.get("_tokens", 0) + client.last_tokens
        state["_cost"] = state.get("_cost", 0.0) + client.last_cost_usd
    except Exception as e:  # noqa: BLE001
        state["error"] = str(e)
        state["status"] = "failed"
    return state


def _get_engine():
    from src.config import get_engine

    return get_engine()


def should_repair(state: State) -> str:
    if os.getenv("ABLATE_NO_REPAIR", "false").lower() == "true":
        return "end"
    if state.get("status") in ("ok", "rejected", "failed"):
        return "end"
    if state.get("attempts", 0) >= 2:
        return "end"
    return "repair"


def build_graph():
    g = StateGraph(State)
    g.add_node("schema_linking", schema_linking)
    g.add_node("retrieve_examples", retrieve_examples)
    g.add_node("generate", generate)
    g.add_node("execute", execute)
    g.add_node("repair", repair)
    g.set_entry_point("schema_linking")
    g.add_edge("schema_linking", "retrieve_examples")
    g.add_edge("retrieve_examples", "generate")
    g.add_edge("generate", "execute")
    g.add_conditional_edges("execute", should_repair, {"repair": "repair", "end": END})
    g.add_edge("repair", "execute")
    return g.compile()


def run(question: str) -> State:
    graph = build_graph()
    state: State = {"question": question, "attempts": 0}
    return graph.invoke(state)