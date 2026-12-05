"""Helper bersama untuk semua halaman."""
import streamlit as st


def get_ctx():
    return st.session_state["ctx"]


def freq_selector(key: str, default: str = "Harian", options=("Harian", "Mingguan", "Bulanan")) -> str:
    """Pilih granularitas waktu → kode 'D' / 'W' / 'M'."""
    choice = st.radio("Granularitas", list(options), index=list(options).index(default), horizontal=True,
                      key=key, label_visibility="collapsed")
    return {"Harian": "D", "Mingguan": "W", "Bulanan": "M"}[choice]
