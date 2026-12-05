"""Ekspor hasil analisis ke Excel / CSV."""
from __future__ import annotations

import io

import pandas as pd

from . import metrics as M
from .insights import flatten

COLS = {
    "revenue": "Revenue", "profit": "Profit", "qty": "Qty terjual", "orders": "Order", "margin": "Margin (%)",
    "share": "Kontribusi (%)", "avg_price": "Harga rata-rata", "cost": "Biaya (HPP)", "days": "Jumlah hari",
    "revenue_per_day": "Revenue per hari", "qty_per_day": "Qty per hari", "mom_revenue": "Perubahan revenue/hari vs bulan lalu (%)",
}


def analysis_excel(ctx, insights: dict) -> bytes:
    df = ctx.df
    k = M.kpis(df)
    kpi = pd.DataFrame([
        ("Periode", f"{ctx.start:%Y-%m-%d} s/d {ctx.end:%Y-%m-%d}"),
        ("Total Revenue", k["revenue"]), ("Total Sales (unit)", k["sales"]), ("Total Orders (jumlah order per produk)", k["orders"]),
        ("Profit", k["profit"] if k["profit"] is not None else "Tidak tersedia"),
        ("Profit Margin (%)", round(k["margin"], 2) if k["margin"] is not None else "Tidak tersedia"),
        ("Sumber data", ctx.source), ("Status data", "DEMO (dummy)" if ctx.is_demo else "Data aktual"),
    ], columns=["Metrik", "Nilai"])
    monthly = M.monthly(df, ctx.start, ctx.end).rename(columns={"month": "Bulan", **COLS})
    daily = M.timeseries(df, "D", ctx.start, ctx.end).rename(columns={"period": "Tanggal", **COLS})
    cat = M.group_summary(df, "category").rename(columns={"category": "Kategori", **COLS})
    prod = M.group_summary(df, "product").rename(columns={"product": "Produk", "category": "Kategori", **COLS})
    data = df.drop(columns=["month", "weekday", "week"], errors="ignore")

    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="xlsxwriter", datetime_format="yyyy-mm-dd") as xw:
        sheets = {"Ringkasan KPI": kpi, "Bulanan": monthly, "Harian": daily, "Kategori": cat, "Produk": prod,
                  "Insight": flatten(insights), "Data Terfilter": data}
        hdr = xw.book.add_format({"bold": True, "bg_color": "#0B2545", "font_color": "#FFFFFF", "border": 0})
        for name, d in sheets.items():
            if name == "Bulanan":
                d = d.assign(Bulan=d["Bulan"].dt.strftime("%Y-%m"))
            d.to_excel(xw, sheet_name=name, index=False)
            ws = xw.sheets[name]
            for i, c in enumerate(d.columns):
                ws.write(0, i, c, hdr)
                width = min(60, max(12, int(d[c].astype(str).str.len().quantile(0.9)) + 2 if len(d) else 12, len(str(c)) + 2))
                ws.set_column(i, i, width)
            ws.freeze_panes(1, 0)
    return buf.getvalue()


def csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8-sig")
