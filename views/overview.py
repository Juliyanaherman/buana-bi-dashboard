import streamlit as st

from core import charts, fmt
from core import metrics as M
from core.components import card, kpi_grid, note, page_header, plot
from ._common import freq_selector, get_ctx


def render():
    ctx = get_ctx()
    df = ctx.df
    page_header("Overview", "Ringkasan kinerja bisnis berdasarkan filter yang aktif", ctx)

    k = M.kpis(df)
    prev, n = M.previous_kpis(ctx)
    d = lambda key: M.pct_change(k[key], prev[key]) if prev else None
    foot = f"vs {n} hari sebelumnya" if prev else "periode pembanding tidak tersedia"

    kpi_grid([
        {"label": "Total Revenue", "value": fmt.rp(k["revenue"]), "delta": d("revenue"), "foot": foot},
        {"label": "Total Sales (unit)", "value": fmt.num(k["sales"]), "delta": d("sales"), "foot": foot},
        {"label": "Total Orders", "value": fmt.num(k["orders"]), "delta": d("orders"),
         "foot": "order per produk" if not ctx.has_order_id else foot},
        {"label": "Profit", "value": fmt.rp(k["profit"]) if k["profit"] is not None else None, "delta": d("profit"), "foot": foot,
         "na_note": "Tidak ada data biaya/profit"},
        {"label": "Profit Margin", "value": fmt.pct(k["margin"]) if k["margin"] is not None else None,
         "delta": (k["margin"] - prev["margin"]) if prev and prev["margin"] is not None and k["margin"] is not None else None,
         "foot": "poin vs sebelumnya" if prev else "dari revenue", "na_note": "Tidak ada data biaya/profit"},
    ])
    if not ctx.has_order_id:
        note("<b>Catatan definisi:</b> <i>Total Orders</i> = jumlah order per produk yang tercatat pada data (satu struk dengan beberapa produk "
             "terhitung beberapa kali), bukan jumlah struk unik. Untuk jumlah struk yang tepat, sertakan kolom ID order.", "info")

    c1, c2 = st.columns([2, 1])
    with c1:
        with card("Tren Revenue", "Garis putus-putus = rata-rata bergerak"):
            f = freq_selector("ov_freq")
            ts = M.timeseries(df, f, ctx.start, ctx.end)
            ma = {"D": 7, "W": 4, "M": None}[f]
            plot(charts.trend(ts, "revenue", "Revenue", ma=ma), "ov_trend")
    with c2:
        with card("Revenue per Kategori", "Kontribusi terhadap total"):
            cat = M.group_summary(df, "category")
            plot(charts.donut(cat, "category", "revenue", hole_label=fmt.rp_short(k["revenue"])), "ov_donut")

    c3, c4 = st.columns(2)
    with c3:
        with card("5 Produk Terlaris", "Berdasarkan jumlah unit terjual"):
            top = M.group_summary(df, "product").sort_values("qty", ascending=False).head(5)
            plot(charts.hbar(top, "qty", "product", "Qty", height=300), "ov_top")
    with c4:
        with card("Revenue Bulanan", "Total per bulan kalender"):
            m = M.monthly(df, ctx.start, ctx.end)
            plot(charts.month_bar(m, "revenue", "Revenue"), "ov_month")
            if len(m) and (m["days"] < 28).any():
                st.caption("Bulan dengan hari < 28 berarti sebagian bulan berada di luar rentang filter.")
