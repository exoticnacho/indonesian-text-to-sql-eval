"""Chat UI: pertanyaan -> SQL (ditampilkan) -> tabel hasil."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pandas as pd
import streamlit as st
from sqlalchemy import text

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.guardrails.validator import validate
from src.llm.graph import run

st.set_page_config(page_title="Text-to-SQL", layout="wide")
st.title("Text-to-SQL — Database Pendidikan")
st.caption("SQL yang dihasilkan selalu ditampilkan. Guardrail: hanya SELECT.")

if "history" not in st.session_state:
    st.session_state.history = []

question = st.text_input("Pertanyaan")
if st.button("Jalankan") and question:
    result = run(question)
    sql = result.get("sql", "")
    rows = result.get("result", [])
    error = result.get("error", "")
    status = result.get("status", "")

    st.subheader("SQL yang dihasilkan")
    st.code(sql or "(kosong)", language="sql")
    st.write(f"status: {status} | percobaan perbaikan: {result.get('attempts', 0)}")

    if error:
        st.error(error)

    if rows:
        st.subheader("Hasil")
        st.dataframe(pd.DataFrame(rows), use_container_width=True)
    elif status == "ok":
        st.info("Query berhasil tapi tidak mengembalikan baris.")

    st.session_state.history.append({"q": question, "sql": sql, "status": status})

st.subheader("Riwayat")
for h in reversed(st.session_state.history[-10:]):
    st.write(f"- {h['q']}  →  {h['status']}")