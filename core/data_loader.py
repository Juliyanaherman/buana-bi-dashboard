"""Membaca dataset (CSV/Excel), deteksi kolom otomatis, dan data DEMO."""
from __future__ import annotations

import io
import os
import re

import numpy as np
import pandas as pd

from . import config as C


# --------------------------------------------------------------------- membaca file
def excel_sheets(file) -> list[str]:
    file.seek(0) if hasattr(file, "seek") else None
    return pd.ExcelFile(file).sheet_names


def read_table(file, name: str, sheet: str | int | None = 0) -> pd.DataFrame:
    """Baca CSV / Excel dari path atau objek upload."""
    ext = os.path.splitext(name)[1].lower()
    if hasattr(file, "seek"):
        file.seek(0)
    if ext in (".xlsx", ".xlsm", ".xls"):
        return pd.read_excel(file, sheet_name=sheet if sheet is not None else 0)
    if ext in (".csv", ".txt", ".tsv"):
        raw = file.read() if hasattr(file, "read") else open(file, "rb").read()
        for enc in ("utf-8-sig", "utf-8", "latin-1"):
            try:
                text = raw.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        return pd.read_csv(io.StringIO(text), sep=None, engine="python")
    raise ValueError(f"Format file tidak didukung: {ext}. Gunakan CSV atau Excel (.xlsx).")


# ------------------------------------------------------------- deteksi kolom otomatis
def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", str(s).strip().lower().replace("_", " "))


def auto_map(columns: list[str]) -> dict[str, str | None]:
    """Cocokkan kolom dataset ke skema standar. Mengembalikan {key: nama_kolom|None}."""
    norm = {c: _norm(c) for c in columns}
    used: set[str] = set()
    mapping: dict[str, str | None] = {k: None for k in C.SCHEMA}
    # pass 1: persis
    for key, aliases in C.ALIASES.items():
        for al in aliases:
            hit = next((c for c, n in norm.items() if n == _norm(al) and c not in used), None)
            if hit:
                mapping[key] = hit
                used.add(hit)
                break
    # pass 2: mengandung kata (hanya untuk yang belum ketemu)
    for key, aliases in C.ALIASES.items():
        if mapping[key]:
            continue
        for al in aliases:
            if len(al) < 4:
                continue
            hit = next((c for c, n in norm.items() if _norm(al) in n and c not in used), None)
            if hit:
                mapping[key] = hit
                used.add(hit)
                break
    return mapping


# -------------------------------------------------------------------- aturan asosiasi
def load_rules(file, name: str) -> pd.DataFrame:
    """Muat tabel association rules. Mendukung kolom Antecedent/Consequent atau 'A, B → C'."""
    df = read_table(file, name)
    cols = {c.lower().strip(): c for c in df.columns}
    if "antecedent" in cols and "consequent" in cols:
        out = df.rename(columns={cols["antecedent"]: "Antecedent", cols["consequent"]: "Consequent"})
    else:
        rule_col = next((c for k, c in cols.items() if "aturan" in k or "rule" in k), None)
        if rule_col is None:
            raise ValueError("Kolom 'Antecedent' & 'Consequent' (atau 'Aturan Asosiasi') tidak ditemukan.")
        parts = df[rule_col].astype(str).str.split("→", n=1, expand=True)
        out = df.copy()
        out["Antecedent"] = parts[0].str.strip()
        out["Consequent"] = parts[1].str.strip()
    for k in ("support", "confidence", "lift"):
        if k not in {c.lower() for c in out.columns}:
            raise ValueError(f"Kolom '{k}' tidak ditemukan pada file rules.")
    out = out.rename(columns={c: c.lower() for c in out.columns if c.lower() in ("support", "confidence", "lift")})
    out = out[["Antecedent", "Consequent", "support", "confidence", "lift"]].copy()
    out["Antecedent"] = out["Antecedent"].astype(str).str.strip()
    out["Consequent"] = out["Consequent"].astype(str).str.strip()
    for k in ("support", "confidence", "lift"):
        out[k] = pd.to_numeric(out[k], errors="coerce")
    return out.dropna().reset_index(drop=True)


# ------------------------------------------------------------------------ data DEMO
def build_demo() -> pd.DataFrame:
    """Data dummy untuk demonstrasi (BUKAN data nyata). Selalu diberi label DEMO di UI."""
    rng = np.random.default_rng(42)
    catalog = {
        "Kopi Susu": ("Kopi", 18000, 0.42), "Americano": ("Kopi", 16000, 0.30),
        "Latte": ("Kopi", 22000, 0.40), "Cappuccino": ("Kopi", 22000, 0.38),
        "Matcha": ("Non Kopi", 24000, 0.45), "Coklat": ("Non Kopi", 20000, 0.44),
        "Red Velvet": ("Non Kopi", 23000, 0.46), "Teh Lemon": ("Non Kopi", 12000, 0.28),
        "Roti Bakar": ("Snack", 15000, 0.40), "Kentang Goreng": ("Snack", 14000, 0.35),
        "Croissant": ("Snack", 19000, 0.50),
    }
    dates = pd.date_range("2025-01-01", "2025-06-30", freq="D")
    custs = [f"CUST-{i:03d}" for i in range(1, 181)]
    rows = []
    for d in dates:
        weekend = d.weekday() >= 5
        for p, (cat, price, cr) in catalog.items():
            if rng.random() < 0.8:
                q = int(rng.poisson(5 if weekend else 3)) + 1
                growth = 1 + (d - dates[0]).days / 600
                q = max(1, int(round(q * growth)))
                rev = q * price
                rows.append({
                    "tanggal": d, "produk": p, "kategori": cat, "qty": q, "revenue": rev,
                    "hpp": int(rev * cr), "pelanggan": rng.choice(custs),
                })
    df = pd.DataFrame(rows)
    df["profit"] = df["revenue"] - df["hpp"]
    return df
