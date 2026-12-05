"""Pengelolaan session state: dataset aktif, pemetaan kolom, hasil cleaning, dan rules."""
from __future__ import annotations

import os
import time

import pandas as pd
import streamlit as st

from . import config as C
from .cleaning import CleanOptions, CleanResult, clean
from .data_loader import auto_map, build_demo, load_rules, read_table

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _path(rel: str) -> str:
    return os.path.join(ROOT, rel)


def set_sales(raw: pd.DataFrame, name: str, is_demo: bool = False) -> None:
    ss = st.session_state
    ss["sales_raw"] = raw
    ss["sales_name"] = name
    ss["is_demo"] = is_demo
    ss["mapping"] = auto_map(list(raw.columns))
    ss["dataset_id"] = int(time.time() * 1000)


def set_rules(rules: pd.DataFrame | None, name: str = "") -> None:
    st.session_state["rules"] = rules
    st.session_state["rules_name"] = name


def init() -> None:
    """Muat dataset bawaan sekali per sesi. Bila file tidak ada → data DEMO."""
    ss = st.session_state
    if "sales_raw" in ss:
        return
    ss["clean_opts"] = CleanOptions()
    p = _path(C.DEFAULT_SALES_FILE)
    if os.path.exists(p):
        raw = read_table(p, p)
        set_sales(raw, os.path.basename(p), is_demo=False)
    else:
        set_sales(build_demo(), "Data DEMO (dummy)", is_demo=True)
    rp = _path(C.DEFAULT_RULES_FILE)
    if "rules" not in ss:
        try:
            set_rules(load_rules(rp, rp), os.path.basename(rp)) if os.path.exists(rp) else set_rules(None)
        except Exception:
            set_rules(None)


@st.cache_data(show_spinner=False)
def _clean_cached(raw: pd.DataFrame, mapping_items: tuple, opt_key: tuple) -> CleanResult:
    return clean(raw, dict(mapping_items), CleanOptions(*opt_key))


def get_clean() -> CleanResult:
    ss = st.session_state
    # nilai widget pemetaan (bila sedang tampil) lebih baru daripada salinan di session state
    for key in C.SCHEMA:
        v = ss.get(f"map_{ss['dataset_id']}_{key}")
        if v is not None:
            ss["mapping"][key] = None if v == "— tidak ada —" else v
    mapping = tuple(sorted(ss["mapping"].items(), key=lambda kv: kv[0]))
    return _clean_cached(ss["sales_raw"], mapping, ss["clean_opts"].key())
