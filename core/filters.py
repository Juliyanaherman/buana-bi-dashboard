"""Filter global (sidebar). Hasilnya dibagikan ke semua halaman lewat objek Context."""
from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd
import streamlit as st

from .cleaning import CleanResult


@dataclass
class Context:
    full: pd.DataFrame            # terfilter kategori/produk, TANPA filter tanggal (untuk periode pembanding)
    df: pd.DataFrame              # terfilter penuh (tanggal + kategori + produk)
    data_min: pd.Timestamp        # rentang data keseluruhan
    data_max: pd.Timestamp
    start: pd.Timestamp
    end: pd.Timestamp
    is_demo: bool
    source: str
    clean: CleanResult
    rules: pd.DataFrame | None
    has_profit: bool
    has_customer: bool
    has_order_id: bool
    n_filters: int = 0
    selected_categories: list = field(default_factory=list)
    selected_products: list = field(default_factory=list)


def _reset(keys: list[str]) -> None:
    for k in keys:
        st.session_state.pop(k, None)


def build_context(res: CleanResult) -> Context | None:
    ss = st.session_state
    base = res.df
    if base.empty:
        return None
    did = ss["dataset_id"]
    k_date, k_cat, k_prod = f"f_date_{did}", f"f_cat_{did}", f"f_prod_{did}"
    dmin, dmax = base["date"].min(), base["date"].max()

    with st.sidebar:
        st.markdown('<div class="side-title">Filter global</div>', unsafe_allow_html=True)
        rng = st.date_input(
            "Periode", value=(dmin.date(), dmax.date()), min_value=dmin.date(), max_value=dmax.date(),
            key=k_date, format="DD/MM/YYYY",
        )
        if isinstance(rng, (tuple, list)):
            s = rng[0]
            e = rng[1] if len(rng) > 1 else rng[0]
        else:
            s = e = rng
        start, end = pd.Timestamp(s), pd.Timestamp(e)

        cats = sorted(base["category"].unique())
        sel_cat = st.multiselect("Kategori", cats, key=k_cat, placeholder="Semua kategori")
        sub = base[base["category"].isin(sel_cat)] if sel_cat else base
        prods = sorted(sub["product"].unique())
        valid = [p for p in ss.get(k_prod, []) if p in prods]
        if valid != ss.get(k_prod, []):
            ss[k_prod] = valid
        sel_prod = st.multiselect("Produk", prods, key=k_prod, placeholder="Semua produk")
        st.button("Reset filter", on_click=_reset, args=([k_date, k_cat, k_prod],), width="stretch")

    full = sub[sub["product"].isin(sel_prod)] if sel_prod else sub
    df = full[(full["date"] >= start) & (full["date"] <= end)]
    n_filters = int(sel_cat != []) + int(sel_prod != []) + int((start, end) != (dmin, dmax))
    return Context(
        full=full, df=df, data_min=dmin, data_max=dmax, start=start, end=end,
        is_demo=ss["is_demo"], source=ss["sales_name"], clean=res, rules=ss.get("rules"),
        has_profit=res.flags.get("has_profit", False), has_customer=res.flags.get("has_customer", False),
        has_order_id=res.flags.get("has_order_id", False), n_filters=n_filters,
        selected_categories=sel_cat, selected_products=sel_prod,
    )
