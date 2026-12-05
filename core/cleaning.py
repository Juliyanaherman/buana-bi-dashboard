"""Standardisasi kolom dan pembersihan data. Setiap langkah dilaporkan (tidak ada perubahan diam-diam)."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from . import config as C


@dataclass
class CleanOptions:
    strip_text: bool = True
    drop_duplicates: bool = True
    drop_invalid_qty: bool = True      # qty <= 0 atau revenue < 0
    fill_category: bool = True
    drop_missing_core: bool = True     # buang baris tanpa tanggal / produk / angka inti

    def key(self) -> tuple:
        return tuple(self.__dict__.values())


@dataclass
class CleanResult:
    df: pd.DataFrame
    report: list[tuple[str, int]] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    flags: dict = field(default_factory=dict)


def to_number(s: pd.Series) -> pd.Series:
    """Ubah kolom ke numerik, menangani 'Rp 1.250.000' dan '1,250,000.50'."""
    if pd.api.types.is_numeric_dtype(s):
        return pd.to_numeric(s, errors="coerce")

    def conv(v):
        if pd.isna(v):
            return np.nan
        t = re.sub(r"[^\d,.\-]", "", str(v))
        if not t or t in "-.,":
            return np.nan
        if "," in t and "." in t:
            # pemisah desimal = yang muncul terakhir
            if t.rfind(",") > t.rfind("."):
                t = t.replace(".", "").replace(",", ".")
            else:
                t = t.replace(",", "")
        elif "," in t:
            t = t.replace(",", ".") if re.fullmatch(r"-?\d+,\d{1,2}", t) else t.replace(",", "")
        elif "." in t and re.fullmatch(r"-?\d{1,3}(\.\d{3})+", t):
            t = t.replace(".", "")
        try:
            return float(t)
        except ValueError:
            return np.nan

    return s.map(conv)


def standardize(raw: pd.DataFrame, mapping: dict[str, str | None]) -> pd.DataFrame:
    """Ubah dataset mentah ke skema standar berdasarkan pemetaan kolom."""
    out = pd.DataFrame(index=raw.index)
    for key in C.SCHEMA:
        col = mapping.get(key)
        if col and col in raw.columns:
            out[key] = raw[col]
    return out


def clean(raw: pd.DataFrame, mapping: dict[str, str | None], opt: CleanOptions) -> CleanResult:
    res = CleanResult(df=pd.DataFrame())
    miss = [C.SCHEMA[k][0] for k, (_, req) in C.SCHEMA.items() if req and not mapping.get(k)]
    if miss:
        res.notes.append("Kolom wajib belum dipetakan: " + ", ".join(miss))
        return res

    df = standardize(raw, mapping)
    n0 = len(df)
    res.report.append(("Baris awal", n0))

    # tipe data
    if not pd.api.types.is_datetime64_any_dtype(df["date"]):
        df["date"] = pd.to_datetime(df["date"], errors="coerce", dayfirst=True)
    df["date"] = df["date"].dt.normalize()
    for k in ("qty", "revenue", "cost", "profit", "orders"):
        if k in df:
            df[k] = to_number(df[k])

    if opt.strip_text:
        for k in ("product", "category", "customer", "order_id"):
            if k in df:
                df[k] = df[k].astype("string").str.strip().str.replace(r"\s+", " ", regex=True)
                df[k] = df[k].replace({"": pd.NA, "nan": pd.NA, "None": pd.NA})

    if opt.drop_missing_core:
        core = ["date", "product", "qty", "revenue"]
        bad = df[core].isna().any(axis=1)
        res.report.append(("Baris dibuang: nilai inti kosong / tidak terbaca", int(bad.sum())))
        df = df[~bad]

    if opt.drop_duplicates:
        before = len(df)
        df = df.drop_duplicates()
        res.report.append(("Baris duplikat dibuang", before - len(df)))

    if opt.drop_invalid_qty:
        bad = (df["qty"] <= 0) | (df["revenue"] < 0)
        res.report.append(("Baris dibuang: qty ≤ 0 atau revenue negatif", int(bad.sum())))
        df = df[~bad]

    # kategori
    if "category" not in df:
        df["category"] = "Tanpa Kategori"
        res.notes.append("Kolom kategori tidak ada — semua produk dikelompokkan sebagai 'Tanpa Kategori'.")
    elif opt.fill_category:
        n = int(df["category"].isna().sum())
        df["category"] = df["category"].fillna("Tanpa Kategori")
        res.report.append(("Kategori kosong diisi 'Tanpa Kategori'", n))

    # biaya & profit
    has_cost, has_profit = "cost" in df, "profit" in df
    if has_profit and not has_cost:
        df["cost"] = df["revenue"] - df["profit"]
    elif has_cost and not has_profit:
        df["profit"] = df["revenue"] - df["cost"]
    elif not has_cost and not has_profit:
        df["cost"], df["profit"] = np.nan, np.nan
        res.notes.append("Tidak ada kolom biaya/profit — analisis profit dan margin dinonaktifkan.")
    if df["profit"].notna().any():
        mism = int(((df["revenue"] - df["cost"] - df["profit"]).abs() > 1).sum()) if (has_cost and has_profit) else 0
        if mism:
            res.notes.append(f"{mism} baris: profit ≠ revenue − biaya (nilai profit dari file dipakai apa adanya).")

    # orders
    if "orders" not in df:
        df["orders"] = 1
        res.notes.append("Kolom jumlah order tidak ada — tiap baris dihitung 1 order.")
    df["orders"] = df["orders"].fillna(1)

    df["category"] = df["category"].astype(str)
    df["product"] = df["product"].astype(str)
    if "customer" in df:
        df["customer"] = df["customer"].astype("string")
        if df["customer"].isna().all():
            df = df.drop(columns="customer")
        else:
            df["customer"] = df["customer"].fillna("(tanpa nama)")
    if "order_id" in df and df["order_id"].isna().all():
        df = df.drop(columns="order_id")

    # turunan waktu
    df["month"] = df["date"].dt.to_period("M").dt.to_timestamp()
    df["weekday"] = df["date"].dt.weekday
    df["week"] = (df["date"] - pd.to_timedelta(df["date"].dt.weekday, unit="D"))
    df = df.reset_index(drop=True)

    # penanda kualitas data
    zero_cost = df[(df["cost"] == 0) & (df["revenue"] > 0)]["product"].unique().tolist() if df["cost"].notna().any() else []
    res.flags["zero_cost_products"] = sorted(zero_cost)
    res.flags["has_customer"] = "customer" in df
    res.flags["has_order_id"] = "order_id" in df
    res.flags["has_profit"] = bool(df["profit"].notna().any())
    res.report.append(("Baris akhir (dipakai dashboard)", len(df)))
    res.df = df
    return res
