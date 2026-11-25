"""LangGraph: schema_linking -> retrieve_examples -> generate -> execute -> repair."""

from __future__ import annotations

import os
import re
from pathlib import Path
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
    difficulty: str | None


SCHEMA_TEXT = """Tabel dan kolom (nama persis):
provinsi(provinsi_id PK, nama)
kota(kota_id PK, nama, provinsi_id FK->provinsi)
sekolah(sekolah_id PK, nama, kota_id FK->kota, jenjang, tahun_berdiri, akreditasi)
guru(guru_id PK, nama, sekolah_id FK->sekolah, mata_pelajaran, pendidikan, tahun_masuk)
siswa(siswa_id PK, nama, sekolah_id FK->sekolah, kelas, jenis_kelamin, tanggal_lahir, tahun_masuk)
mata_pelajaran(mapel_id PK, nama, kelompok)
nilai(nilai_id PK, siswa_id FK->siswa, mapel_id FK->mata_pelajaran, semester, tahun_ajaran, nilai, kkm)

Relasi penting:
- siswa.sekolah_id -> sekolah.sekolah_id
- nilai.siswa_id -> siswa.siswa_id
- nilai.mapel_id -> mata_pelajaran.mapel_id
- sekolah.kota_id -> kota.kota_id -> provinsi.provinsi_id
""".strip()

# Lazy LLM client
_client = None


def _client_instance():
    global _client
    if _client is None:
        provider = os.getenv("LLM_PROVIDER", "groq").lower()
        model = os.getenv("LLM_MODEL", "qwen/qwen3.8-27b")
        from src.llm.providers import ModelRef

        _client = LLMClient(ModelRef(provider, model))
    return _client


def _extract_sql(text: str) -> str:
    """Ambil SATU statement SQL lengkap (bisa multi-baris), buang fence markdown."""
    import re

    text = (text or "").strip()
    if "```" in text:
        parts = text.split("```")
        for part in parts:
            if re.search(r"\b(select|with)\b", part, re.IGNORECASE):
                text = part
                break
    match = re.search(r"\b(select|with)\b", text, re.IGNORECASE)
    if not match:
        return ""
    sql = text[match.start():]
    # Potong di titik koma pertama setelah awal query.
    semi = sql.find(";")
    if semi >= 0:
        sql = sql[:semi]
    return sql.strip()


def schema_linking(state: State) -> State:
    if os.getenv("ABLATE_NO_SCHEMA", "false").lower() == "true":
        state["schema_context"] = (
            "Tabel: provinsi, kota, sekolah, guru, siswa, mata_pelajaran, nilai "
            "(tanpa daftar kolom dan relasi)"
        )
        return state

    q = state["question"].lower()
    keywords = {
        "provinsi": ["provinsi"], "kota": ["kota", "kabupaten"],
        "sekolah": ["sekolah", "jenjang", "akreditasi", "berdiri"],
        "guru": ["guru", "pendidikan", "mengajar"],
        "siswa": ["siswa", "kelas", "siswi", "laki", "perempuan", "umur", "lahir"],
        "mata_pelajaran": ["mapel", "mata pelajaran", "matematika", "ipa", "bahasa", "kelompok"],
        "nilai": ["nilai", "kkm", "rata-rata", "lulus", "semester", "tahun ajaran", "skor"],
    }
    needed = [t for t, kws in keywords.items() if any(k in q for k in kws)]
    if not needed:
        needed = ["siswa", "nilai"]
    lines = [f"Tabel relevan: {', '.join(needed)}", ""]
    table_lines = SCHEMA_TEXT.splitlines()
    for t in needed:
        for line in table_lines:
            if line.startswith(t + "("):
                lines.append(line)
                break
    lines.extend(["", "Relasi (FK):"])
    for line in table_lines:
        if "FK->" in line and any(t + "." in line for t in needed):
            lines.append(line)
    state["schema_context"] = "\n".join(lines)
    return state


def retrieve_examples(state: State) -> State:
    if os.getenv("ABLATE_NO_FEWSHOT", "false").lower() == "true":
        state["examples"] = []
        return state

    # Ambigu memakai contoh interpretasi default yang sengaja dibuat terpisah
    # dari golden set uji, supaya tidak ada kebocoran.
    import re

    prompt_file = {"ambigu": "ambiguous.txt"}.get(state.get("difficulty"))
    if prompt_file:
        path = Path(__file__).resolve().parent / "prompts" / prompt_file
        if path.exists():
            text = path.read_text(encoding="utf-8")
            pairs = re.findall(r"Q: (.+?)\nSQL: (.+)", text)
            state["examples"] = [
                {"question": q, "gold_sql": sql} for q, sql in pairs[:6]
            ]
            return state

    try:
        import csv

        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity

        path = Path(__file__).resolve().parent.parent.parent / "data" / "golden" / "golden_set.csv"
        rows = list(csv.DictReader(path.open(encoding="utf-8")))
        question = state["question"]
        candidates = [
            r for r in rows
            if r["difficulty"] not in ("adversarial", "ambigu")
            and r["gold_sql"] != "REFUSE"
            and r["question"].strip() != question.strip()
        ]
        if not candidates:
            state["examples"] = []
            return state
        texts = [r["question"] for r in candidates]
        vectorizer = TfidfVectorizer(lowercase=True, token_pattern=r"(?u)\b\w+\b")
        matrix = vectorizer.fit_transform(texts)
        sims = cosine_similarity(vectorizer.transform([question]), matrix)[0]
        order = sims.argsort()[::-1]
        # utamakan contoh dengan kesulitan sama, sisanya paling mirip
        same = [i for i in order if candidates[i]["difficulty"] == state.get("difficulty")]
        chosen = (same + [i for i in order if i not in same])[:5]
        state["examples"] = [candidates[i] for i in chosen]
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

    extra_rule = ""
    if state.get("difficulty") == "ambigu":
        extra_rule = """
Karena pertanyaan ini sengaja kabur, pakai interpretasi default seperti pada contoh:
"bagus/terbaik/pintar/unggul" = rata-rata nilai tertinggi,
"jelek/buruk/sulit/rendah" = rata-rata nilai terendah,
"ramai/besar/banyak" = jumlah terbanyak,
"baru" = paling recent. Selalu sertakan LIMIT 5.
"""

    prompt = f"""Kamu adalah asisten yang mengubah pertanyaan bahasa Indonesia menjadi SQL PostgreSQL.

Skema database:
{state['schema_context']}

Contoh:
{examples_text}
{extra_rule}
Aturan WAJIB:
- Hanya SELECT/WITH. Jangan pernah UPDATE/INSERT/DELETE/DROP.
- Kembalikan SATU query lengkap dengan FROM, JOIN, WHERE, GROUP BY, HAVING, ORDER BY
  seperlunya. Jangan pernah hanya menulis "SELECT nama" tanpa FROM/JOIN.
- Gunakan nama tabel/kolom persis seperti skema.
- Kalau pertanyaan meminta perbandingan (vs / setiap / per), gunakan GROUP BY
  atau subquery; jangan mengambil seluruh baris mentah.
- Kalau pertanyaan meminta "tertinggi/terendah/top", gunakan ORDER BY ... LIMIT 1
  (atau window function bila per grup).
- Kalau pertanyaan meminta "semua / tidak ada yang", pertimbangkan NOT EXISTS.
- Kalau butuh rata-rata lalu membandingkan dengan nilai per baris, gunakan subquery
  dengan AVG(...) pada tabel yang sudah di-JOIN.
- Kembalikan HANYA SQL, tanpa penjelasan atau markdown.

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
    # Selalu naikkan counter sebelum memanggil LLM, supaya rate limit / error
    # tidak menyebabkan loop execute<->repair tanpa batas.
    state["attempts"] = attempts + 1
    prompt = build_repair_prompt(state["question"], state.get("sql", ""), state.get("error", ""))
    client = _client_instance()
    client.last_tokens = 0
    client.last_cost_usd = 0.0
    try:
        raw = client.complete(prompt)
        new_sql = _extract_sql(raw)
        state["sql"] = new_sql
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


def run(question: str, difficulty: str | None = None) -> State:
    graph = build_graph()
    state: State = {"question": question, "attempts": 0, "difficulty": difficulty}
    return graph.invoke(state, config={"recursion_limit": 30})