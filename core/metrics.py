"""Seluruh perhitungan angka. Semua hasil dihitung dari data yang sedang terfilter."""
from __future__ import annotations

import numpy as np
import pandas as pd


def n_orders(df: pd.DataFrame) -> float:
    if df.empty:
        return 0.0
    return float(df["order_id"].nunique()) if "order_id" in df else float(df["orders"].sum())


def kpis(df: pd.DataFrame) -> dict:
    rev = float(df["revenue"].sum())
    has_profit = df["profit"].notna().any() if not df.empty else False
    profit = float(df["profit"].sum()) if has_profit else None
    return {
        "revenue": rev,
        "sales": float(df["qty"].sum()),
        "orders": n_orders(df),
        "customers": int(df["customer"].nunique()) if "customer" in df and not df.empty else None,
        "profit": profit,
        "margin": (profit / rev * 100) if (profit is not None and rev > 0) else None,
    }


def pct_change(cur, prev):
    if cur is None or prev is None or prev == 0 or pd.isna(prev):
        return None
    return (cur - prev) / abs(prev) * 100


def previous_window(start: pd.Timestamp, end: pd.Timestamp):
    n = (end - start).days + 1
    pe = start - pd.Timedelta(days=1)
    ps = pe - pd.Timedelta(days=n - 1)
    return ps, pe, n


def previous_kpis(ctx) -> tuple[dict | None, int]:
    """KPI periode pembanding dengan panjang sama; None bila datanya tidak mencakup penuh."""
    ps, pe, n = previous_window(ctx.start, ctx.end)
    if ps < ctx.data_min:
        return None, n
    prev = ctx.full[(ctx.full["date"] >= ps) & (ctx.full["date"] <= pe)]
    if prev.empty:
        return None, n
    return kpis(prev), n


def timeseries(df: pd.DataFrame, freq: str = "D", start=None, end=None) -> pd.DataFrame:
    key = {"D": "date", "W": "week", "M": "month"}[freq]
    g = df.groupby(key)
    out = pd.DataFrame({
        "revenue": g["revenue"].sum(),
        "cost": g["cost"].sum(min_count=1),
        "profit": g["profit"].sum(min_count=1),
        "qty": g["qty"].sum(),
        "orders": g["order_id"].nunique() if "order_id" in df else g["orders"].sum(),
    })
    if freq == "D" and start is not None and end is not None:
        out = out.reindex(pd.date_range(start, end, freq="D"))
        out[["revenue", "qty", "orders"]] = out[["revenue", "qty", "orders"]].fillna(0)
        out[["cost", "profit"]] = out[["cost", "profit"]].fillna(0) if df["profit"].notna().any() else out[["cost", "profit"]]
    out["margin"] = np.where(out["revenue"] > 0, out["profit"] / out["revenue"] * 100, np.nan)
    out.index.name = "period"
    return out.reset_index()


def month_days(start: pd.Timestamp, end: pd.Timestamp) -> dict:
    """Jumlah hari kalender tiap bulan yang berada di dalam rentang filter."""
    res = {}
    for m in pd.period_range(start, end, freq="M"):
        s = max(m.start_time.normalize(), start)
        e = min(m.end_time.normalize(), end)
        res[m.to_timestamp()] = (e - s).days + 1
    return res


def monthly(df: pd.DataFrame, start, end) -> pd.DataFrame:
    ts = timeseries(df, "M").rename(columns={"period": "month"})
    md = month_days(start, end)
    ts["days"] = ts["month"].map(md)
    ts["revenue_per_day"] = ts["revenue"] / ts["days"]
    ts["qty_per_day"] = ts["qty"] / ts["days"]
    ts["mom_revenue"] = ts["revenue_per_day"].pct_change() * 100
    return ts


def group_summary(df: pd.DataFrame, by) -> pd.DataFrame:
    g = df.groupby(by)
    out = pd.DataFrame({
        "revenue": g["revenue"].sum(),
        "profit": g["profit"].sum(min_count=1),
        "qty": g["qty"].sum(),
        "orders": g["orders"].sum(),
    })
    out["margin"] = np.where(out["revenue"] > 0, out["profit"] / out["revenue"] * 100, np.nan)
    tot = out["revenue"].sum()
    out["share"] = out["revenue"] / tot * 100 if tot else np.nan
    out["avg_price"] = out["revenue"] / out["qty"]
    return out.reset_index().sort_values("revenue", ascending=False).reset_index(drop=True)


def weekday_summary(df: pd.DataFrame, start, end) -> pd.DataFrame:
    """Rata-rata revenue per hari kalender untuk tiap hari dalam seminggu."""
    days = pd.Series(pd.date_range(start, end, freq="D"))
    cnt = days.dt.weekday.value_counts()
    g = df.groupby("weekday").agg(revenue=("revenue", "sum"), qty=("qty", "sum"), orders=("orders", "sum"))
    g["n_days"] = cnt.reindex(g.index).values
    g["revenue_avg"] = g["revenue"] / g["n_days"]
    g["qty_avg"] = g["qty"] / g["n_days"]
    g["orders_avg"] = g["orders"] / g["n_days"]
    return g.reset_index()


def category_month(df: pd.DataFrame, value: str = "revenue") -> pd.DataFrame:
    return df.pivot_table(index="category", columns="month", values=value, aggfunc="sum", fill_value=0)


# ----------------------------------------------------------------------- pelanggan
def customer_table(ctx) -> pd.DataFrame | None:
    """Ringkasan per pelanggan pada periode terpilih. None bila tidak ada kolom pelanggan."""
    if not ctx.has_customer or ctx.df.empty:
        return None
    first_seen = ctx.full.groupby("customer")["date"].min()
    g = ctx.df.groupby("customer")
    t = pd.DataFrame({
        "revenue": g["revenue"].sum(),
        "orders": g["order_id"].nunique() if ctx.has_order_id else g["orders"].sum(),
        "visit_days": g["date"].nunique(),
        "qty": g["qty"].sum(),
        "last_purchase": g["date"].max(),
    })
    t["first_seen"] = first_seen.reindex(t.index)
    t["segment"] = np.where(t["first_seen"] >= ctx.start, "Baru", "Lama")
    return t.reset_index()


def new_vs_returning_monthly(ctx) -> pd.DataFrame | None:
    if not ctx.has_customer or ctx.df.empty:
        return None
    first_month = ctx.full.groupby("customer")["month"].min()
    d = ctx.df[["customer", "month"]].drop_duplicates()
    d["first_month"] = d["customer"].map(first_month)
    d["segment"] = np.where(d["first_month"] == d["month"], "Baru", "Lama")
    return d.groupby(["month", "segment"]).size().rename("customers").reset_index()


def order_proxy_stats(df: pd.DataFrame) -> dict:
    """Statistik transaksi yang tetap valid tanpa data pelanggan."""
    o = df["orders"].sum()
    return {
        "rev_per_order": df["revenue"].sum() / o if o else np.nan,
        "qty_per_order": df["qty"].sum() / o if o else np.nan,
        "orders_per_day": o / df["date"].nunique() if df["date"].nunique() else np.nan,
    }
