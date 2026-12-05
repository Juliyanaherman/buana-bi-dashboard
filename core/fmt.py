"""Format angka gaya Indonesia (titik ribuan, koma desimal)."""
import math

import pandas as pd


def _ok(x) -> bool:
    return x is not None and not (isinstance(x, float) and math.isnan(x)) and not pd.isna(x)


def num(x, dec: int = 0) -> str:
    if not _ok(x):
        return "—"
    s = f"{x:,.{dec}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def rp(x, dec: int = 0) -> str:
    return f"Rp {num(x, dec)}" if _ok(x) else "—"


def rp_short(x) -> str:
    """Rp 76,4 jt / Rp 1,2 M / Rp 850 rb."""
    if not _ok(x):
        return "—"
    a = abs(x)
    sign = "-" if x < 0 else ""
    if a >= 1e9:
        return f"{sign}Rp {num(a / 1e9, 1)} M"
    if a >= 1e6:
        return f"{sign}Rp {num(a / 1e6, 1)} jt"
    if a >= 1e3:
        return f"{sign}Rp {num(a / 1e3, 0)} rb"
    return f"{sign}Rp {num(a)}"


def pct(x, dec: int = 1, sign: bool = False) -> str:
    if not _ok(x):
        return "—"
    s = f"{x:+.{dec}f}" if sign else f"{x:.{dec}f}"
    return s.replace(".", ",") + "%"
