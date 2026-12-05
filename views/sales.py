import pandas as pd
import streamlit as st

from core import charts, fmt
from core import metrics as M
from core.components import card, page_header, plot
from ._common import freq_selector, get_ctx


def render():
    ctx = get_ctx()
    df = ctx.df
    page_header("Sales Analytics", "Volume penjualan: tren, pola bulanan, dan perbandingan kategori", ctx)

    with card("Tren Penjualan (unit)", "Jumlah unit terjual per periode"):
        f = freq_selector("sa_freq")
        ts = M.timeseries(df, f, ctx.start, ctx.end)
        plot(charts.trend(ts, "qty", "Unit terjual", money=False, ma={"D": 7, "W": 4, "M": None}[f]), "sa_trend")

    c1, c2 = st.columns([2, 3])
    m = M.monthly(df, ctx.start, ctx.end)
    with c1:
        with card("Analisis Penjualan Bulanan", "Unit terjual per bulan"):
            plot(charts.month_bar(m, "qty", "Unit", money=False), "sa_month")
    with c2:
        with card("Ringkasan Bulanan"):
            t = pd.DataFrame({
                "Bulan": [f"{m_.month:02d}/{m_.year}" for m_ in m["month"]], "Unit": m["qty"], "Unit/hari": m["qty_per_day"].round(1),
                "Revenue/hari": m["revenue_per_day"].round(0),
                "Δ Rev/hari": m["mom_revenue"].round(1),
            })
            st.dataframe(t, hide_index=True, width="stretch",
                         column_config={"Revenue/hari": st.column_config.NumberColumn(format="localized"),
                                        "Δ Rev/hari": st.column_config.NumberColumn(format="%+.1f%%")})
            st.caption("Δ dihitung dari rata-rata per hari agar adil untuk bulan dengan jumlah hari berbeda.")

    cat = M.group_summary(df, "category")
    c3, c4 = st.columns(2)
    with c3:
        with card("Penjualan per Kategori", "Unit terjual"):
            plot(charts.hbar(cat.sort_values("qty", ascending=False), "qty", "category", "Unit", height=300), "sa_cat")
    with c4:
        with card("Kategori per Bulan", "Komposisi unit terjual"):
            cm = df.groupby(["month", "category"])["qty"].sum().rename("value").reset_index()
            plot(charts.stacked_category_month(cm, "Unit", money=False), "sa_catm")

    c5, c6 = st.columns(2)
    with c5:
        with card("Pola Hari dalam Seminggu", "Rata-rata unit terjual per hari kalender"):
            w = M.weekday_summary(df, ctx.start, ctx.end)
            plot(charts.weekday_bar(w, "qty_avg", "Unit/hari", money=False), "sa_wd")
    with c6:
        with card("Peta Panas Kategori × Bulan", "Unit terjual"):
            plot(charts.heatmap(M.category_month(df, "qty"), money=False), "sa_heat")
