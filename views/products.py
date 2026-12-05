import plotly.graph_objects as go
import streamlit as st

from core import charts, fmt
from core import config as C
from core import metrics as M
from core.components import card, note, page_header, plot
from ._common import get_ctx


def render():
    ctx = get_ctx()
    df = ctx.df
    page_header("Product Analytics", "Produk terlaris, produk paling menguntungkan, dan perbandingan performa", ctx)
    prod = M.group_summary(df, "product")
    cat_of = df.groupby("product")["category"].first()
    prod["category"] = prod["product"].map(cat_of)

    n = st.slider("Jumlah produk yang ditampilkan pada peringkat", 3, max(3, min(20, len(prod))), min(10, len(prod)), key="pa_n") if len(prod) > 3 else len(prod)

    c1, c2 = st.columns(2)
    with c1:
        with card("Produk Terlaris", "Berdasarkan unit terjual"):
            plot(charts.hbar(prod.sort_values("qty", ascending=False).head(n), "qty", "product", "Unit"), "pa_qty")
    with c2:
        if ctx.has_profit:
            with card("Produk dengan Keuntungan Tertinggi", "Berdasarkan total profit"):
                plot(charts.hbar(prod.sort_values("profit", ascending=False).head(n), "profit", "product", "Profit", money=True, color=C.BLUE), "pa_profit")
        else:
            with card("Produk dengan Revenue Tertinggi", "Data profit tidak tersedia"):
                plot(charts.hbar(prod.sort_values("revenue", ascending=False).head(n), "revenue", "product", "Revenue", money=True, color=C.BLUE), "pa_rev")

    with card("Perbandingan Performa Produk", "Setiap gelembung = satu produk · ukuran = revenue · garis putus-putus = rata-rata margin & median qty"
              if ctx.has_profit else "Revenue dan unit terjual per produk"):
        if ctx.has_profit:
            zc = ctx.clean.flags.get("zero_cost_products", [])
            plot(charts.product_scatter(prod), "pa_scatter")
            if zc:
                st.caption(f"Catatan: {', '.join(zc)} memiliki biaya 0 pada data sehingga margin-nya tampak 100% (kemungkinan HPP belum diisi).")
        else:
            plot(charts.grouped_by_category(prod.head(n).rename(columns={"product": "category"}), {"revenue": "Revenue"}), "pa_cmp")

    with card("Bandingkan Produk Pilihan", "Pilih beberapa produk untuk dibandingkan berdampingan"):
        default = prod.head(4)["product"].tolist()
        sel = st.multiselect("Produk", prod["product"].tolist(), default=default, key="pa_cmp_sel", label_visibility="collapsed")
        if sel:
            s = prod[prod["product"].isin(sel)]
            fig = go.Figure()
            fig.add_bar(x=s["product"], y=s["revenue"], name="Revenue", marker_color=C.NAVY, hovertemplate="Rp %{y:,.0f}<extra>Revenue</extra>")
            if ctx.has_profit:
                fig.add_bar(x=s["product"], y=s["profit"], name="Profit", marker_color=C.BLUE, hovertemplate="Rp %{y:,.0f}<extra>Profit</extra>")
            fig.update_layout(barmode="group", bargap=0.3)
            fig.update_yaxes(tickformat=",.0f")
            plot(charts.style(fig), "pa_cmp2")
        else:
            st.info("Pilih minimal satu produk.")

    with card("Tabel Performa Produk"):
        t = prod[["product", "category", "qty", "revenue", "profit", "margin", "share", "avg_price"]].rename(columns={
            "product": "Produk", "category": "Kategori", "qty": "Unit", "revenue": "Revenue", "profit": "Profit",
            "margin": "Margin (%)", "share": "Kontribusi (%)", "avg_price": "Harga rata-rata"})
        if not ctx.has_profit:
            t = t.drop(columns=["Profit", "Margin (%)"])
        st.dataframe(t, hide_index=True, width="stretch", column_config={
            "Revenue": st.column_config.NumberColumn(format="localized"), "Profit": st.column_config.NumberColumn(format="localized"),
            "Harga rata-rata": st.column_config.NumberColumn(format="localized"),
            "Margin (%)": st.column_config.NumberColumn(format="%.1f"), "Kontribusi (%)": st.column_config.NumberColumn(format="%.1f")})

    _rules(ctx)


def _rules(ctx):
    st.markdown("### Cross-sell: Aturan Asosiasi")
    r = ctx.rules
    if r is None or r.empty:
        note("Belum ada file aturan asosiasi. Unggah di <i>Data Management → Aturan asosiasi</i> untuk menampilkan analisis cross-sell.", "info")
        return
    r = r.copy()
    r["Rule"] = r["Antecedent"] + " → " + r["Consequent"]
    note("Tabel ini berasal dari file aturan asosiasi yang Anda unggah dan <b>tidak ikut terfilter</b> oleh filter tanggal/kategori/produk. "
         "Nilai support pada file merupakan kelipatan 1/91 (jumlah hari pada data), sehingga <b>keranjang tampaknya = hari penjualan</b>: "
         "aturan menunjukkan produk yang cenderung terjual pada hari yang sama, belum tentu dalam satu struk. Konfirmasikan dasar perhitungannya sebelum dipakai untuk paket bundling.", "info")
    c0, c1, c2 = st.columns([2, 1, 1])
    q = c0.text_input("Cari produk dalam aturan", key="pa_rq", placeholder="mis. Pisang Goreng")
    min_l = c1.slider("Lift minimum", 1.0, float(max(1.1, r["lift"].max())), 1.5, 0.05, key="pa_rl")
    min_c = c2.slider("Confidence minimum", 0.0, 1.0, 0.6, 0.05, key="pa_rc")
    f = r[(r["lift"] >= min_l) & (r["confidence"] >= min_c)]
    if q:
        f = f[f["Rule"].str.contains(q, case=False, regex=False)]
    f = f.sort_values(["lift", "confidence"], ascending=False)
    a, b = st.columns([3, 2])
    with a:
        with card(f"Daftar Aturan ({len(f)} dari {len(r)})", "Lift > 1 berarti pasangan produk muncul bersama lebih sering dari kebetulan"):
            st.dataframe(f[["Antecedent", "Consequent", "support", "confidence", "lift"]].rename(columns={"Antecedent": "Jika membeli", "Consequent": "Maka juga"}),
                         hide_index=True, width="stretch", height=380,
                         column_config={"support": st.column_config.NumberColumn(format="%.3f"), "confidence": st.column_config.NumberColumn(format="%.3f"),
                                        "lift": st.column_config.ProgressColumn(format="%.2f", min_value=1.0, max_value=float(r["lift"].max()))})
    with b:
        with card("Support vs Confidence", "Warna & ukuran = lift"):
            plot(charts.rules_scatter(f), "pa_rules")
    cons = f.groupby("Consequent").agg(aturan=("Rule", "count"), lift_rata2=("lift", "mean")).sort_values("aturan", ascending=False).head(8).reset_index()
    if not cons.empty:
        with card("Produk yang Paling Sering Menjadi 'Pasangan'", "Jumlah aturan dengan produk tersebut sebagai konsekuen"):
            plot(charts.hbar(cons, "aturan", "Consequent", "Aturan", height=300), "pa_cons")
