"""Komponen UI: header, KPI card, kartu grafik, notice, insight."""
from __future__ import annotations

import html
from contextlib import contextmanager

import streamlit as st

from . import fmt

_card_i = 0


def page_header(title: str, subtitle: str, ctx) -> None:
    chips = []
    if ctx.is_demo:
        chips.append('<span class="chip demo">DEMO · DATA DUMMY</span>')
    else:
        chips.append('<span class="chip live">● Data aktual</span>')
    chips.append(f'<span class="chip">{html.escape(ctx.source)}</span>')
    chips.append(f'<span class="chip">{ctx.start:%d %b %Y} – {ctx.end:%d %b %Y}</span>')
    chips.append(f'<span class="chip">{fmt.num(len(ctx.df))} baris</span>')
    if ctx.n_filters:
        chips.append(f'<span class="chip">{ctx.n_filters} filter aktif</span>')
    st.markdown(
        f'<div class="topbar"><div><h1>{html.escape(title)}</h1><p>{html.escape(subtitle)}</p></div>'
        f'<div class="chips">{"".join(chips)}</div></div>',
        unsafe_allow_html=True,
    )


def kpi_grid(items: list[dict]) -> None:
    """items: label, value (str|None), delta (float|None), foot (str), na_note (str)."""
    cards = []
    for it in items:
        na = it.get("value") is None
        foot = ""
        if na:
            foot = f'<span>{html.escape(it.get("na_note", "Data tidak tersedia"))}</span>'
        else:
            d = it.get("delta")
            if d is not None:
                cls = "up" if d > 0.05 else "down" if d < -0.05 else "flat"
                arrow = "▲" if d > 0.05 else "▼" if d < -0.05 else "■"
                foot += f'<span class="delta {cls}">{arrow} {fmt.pct(abs(d))}</span>'
            if it.get("foot"):
                foot += f'<span>{html.escape(it["foot"])}</span>'
        cards.append(
            f'<div class="kpi{" na" if na else ""}"><div class="kpi-label">{html.escape(it["label"])}</div>'
            f'<div class="kpi-value">{"—" if na else html.escape(it["value"])}</div><div class="kpi-foot">{foot}</div></div>'
        )
    cls = "kpi-grid k6" if len(items) == 6 else "kpi-grid"
    st.markdown(f'<div class="{cls}">{"".join(cards)}</div>', unsafe_allow_html=True)


@contextmanager
def card(title: str = "", subtitle: str = ""):
    global _card_i
    _card_i += 1
    with st.container(key=f"card_{_card_i}"):
        if title:
            st.markdown(f'<p class="card-title">{html.escape(title)}</p>'
                        + (f'<p class="card-sub">{html.escape(subtitle)}</p>' if subtitle else ""), unsafe_allow_html=True)
        yield


def note(text: str, kind: str = "info") -> None:
    st.markdown(f'<div class="note {kind}">{text}</div>', unsafe_allow_html=True)


def insight(kind: str, title: str, body: str) -> None:
    tag = {"pos": "Positif", "neg": "Perhatian", "rec": "Rekomendasi", "info": "Ringkasan"}[kind]
    st.markdown(
        f'<div class="ins {kind}"><div class="ins-t"><span class="ins-tag">{tag}</span>{html.escape(title)}</div>'
        f'<div class="ins-b">{html.escape(body)}</div></div>',
        unsafe_allow_html=True,
    )


def plot(fig, key: str | None = None) -> None:
    st.plotly_chart(fig, width="stretch", key=key, config={"displaylogo": False, "responsive": True,
                    "modeBarButtonsToRemove": ["lasso2d", "select2d"]})
