import pandas as pd
import streamlit as st

from core import charts, fmt
from core import metrics as M
from core.components import card, kpi_grid, note, page_header, plot
from ._common import freq_selector, get_ctx


def render():
    ctx = get_ctx()
    df = ctx.df
    page_header("Revenue Analytics", "Pendapatan, keuntungan, dan margin", ctx)
    k = M.kpis(df)
    n_days = (ctx.end - ctx.start).days + 1
    kpi_grid([
        {"label": "Revenue", "value": fmt.rp(k["revenue"]), "foot": f"{fmt.rp_short(k['revenue'] / n_days)}/hari"},
        {"label": "Profit", "value": fmt.rp(k["profit"]) if k["profit"] is not None else None, "na_note": "Tidak ada data biaya/profit",
         "foot": f"{fmt.rp_short(k['profit'] / n_days)}/hari" if k["profit"] is not None else ""},
        {"label": "Profit Margin", "value": fmt.pct(k["margin"]) if k["margin"] is not None else None, "na_note": "Tidak ada data biaya/profit"},
        {"label": "Revenue / Unit", "value": fmt.rp(k["revenue"] / k["sales"]) if k["sales"] else None, "foot": "rata-rata harga jual"},
    ])

    with card("Tren Pendapatan & Keuntungan", "Revenue dan profit per periode" if ctx.has_profit else "Revenue per periode"):
        f = freq_selector("ra_freq")
        ts = M.timeseries(df, f, ctx.start, ctx.end)
        plot(charts.revenue_profit_lines(ts) if ctx.has_profit else charts.trend(ts, "revenue", "Revenue", ma={"D": 7, "W": 4, "M": None}[f]), "ra_trend")

    if not ctx.has_profit:
        note("Dataset tidak memiliki kolom biaya/profit, sehingga analisis keuntungan dan margin tidak ditampilkan.", "warn")
        return

    cat = M.group_summary(df, "category")
    c1, c2 = st.columns(2)
    with c1:
        with card("Revenue vs Profit per Kategori"):
            plot(charts.grouped_by_category(cat, {"revenue": "Revenue", "profit": "Profit"}), "ra_catrp")
    with c2:
        with card("Margin Profit per Kategori", "Profit ÷ revenue"):
            c = cat.sort_values("margin", ascending=False)
            fig = charts.hbar(c.assign(m=c["margin"].round(1)), "m", "category", "Margin (%)", height=300)
            fig.update_traces(text=[fmt.pct(v) for v in c["margin"].iloc[::-1]])
            plot(fig, "ra_catm")

    c3, c4 = st.columns([3, 2])
    with c3:
        with card("Tren Margin", "Persentase profit terhadap revenue"):
            ts_m = M.timeseries(df, "W", ctx.start, ctx.end)
            plot(charts.margin_trend(ts_m, k["margin"]), "ra_margin")
            st.caption("Ditampilkan per minggu agar pola tidak terlalu berfluktuasi.")
    with c4:
        with card("Dari Revenue ke Profit"):
            cost = float(df["cost"].sum())
            plot(charts.waterfall(k["revenue"], cost, k["profit"]), "ra_wf")

    with card("Rincian Bulanan"):
        m = M.monthly(df, ctx.start, ctx.end)
        t = pd.DataFrame({"Bulan": [f"{x.month:02d}/{x.year}" for x in m["month"]], "Revenue": m["revenue"], "Biaya": m["cost"],
                          "Profit": m["profit"], "Margin (%)": m["margin"].round(1), "Revenue/hari": m["revenue_per_day"].round(0)})
        st.dataframe(t, hide_index=True, width="stretch",
                     column_config={c: st.column_config.NumberColumn(format="localized") for c in ("Revenue", "Biaya", "Profit", "Revenue/hari")})
