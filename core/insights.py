"""Insight berbasis aturan (rule-based). Setiap kalimat berasal dari angka pada data terfilter."""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config as C
from . import fmt
from . import metrics as M

TREND_THRESHOLD = 3.0   # % perubahan yang dianggap bermakna


def _mname(ts: pd.Timestamp) -> str:
    return f"{C.MONTH_ID[ts.month]} {ts.year}"


def _windows(ctx) -> tuple[tuple[str, pd.DataFrame, float], tuple[str, pd.DataFrame, float]] | None:
    """Dua jendela pembanding: dua bulan terakhir (bila ≥2 bulan) atau dua paruh periode."""
    df = ctx.df
    months = sorted(df["month"].unique())
    if len(months) >= 2:
        md = M.month_days(ctx.start, ctx.end)
        a, b = months[-2], months[-1]
        return ((_mname(a), df[df["month"] == a], md[a]), (_mname(b), df[df["month"] == b], md[b]))
    n = (ctx.end - ctx.start).days + 1
    if n < 14:
        return None
    mid = ctx.start + pd.Timedelta(days=n // 2)
    h1, h2 = df[df["date"] < mid], df[df["date"] >= mid]
    return (("paruh pertama", h1, n // 2), ("paruh kedua", h2, n - n // 2))


def generate(ctx) -> dict[str, list[dict]]:
    df = ctx.df
    out: dict[str, list[dict]] = {"summary": [], "pos": [], "neg": [], "rec": []}
    if df.empty:
        return out

    def add(sec, kind, title, body):
        out[sec].append({"kind": kind, "title": title, "body": body})

    k = M.kpis(df)
    n_days = (ctx.end - ctx.start).days + 1
    prod = M.group_summary(df, "product")
    cat = M.group_summary(df, "category")
    has_profit = ctx.has_profit and k["profit"] is not None

    # -------------------------------------------------------------- ringkasan
    add("summary", "info", "Gambaran umum periode",
        f"Pada {ctx.start:%d %b %Y} – {ctx.end:%d %b %Y} ({n_days} hari), bisnis mencatat revenue {fmt.rp(k['revenue'])} "
        f"dari {fmt.num(k['sales'])} unit terjual, rata-rata {fmt.rp_short(k['revenue'] / n_days)} per hari.")
    if has_profit:
        add("summary", "info", "Profitabilitas",
            f"Profit {fmt.rp(k['profit'])} dengan margin {fmt.pct(k['margin'])} dari revenue.")
    top_c = cat.iloc[0]
    add("summary", "info", "Kategori utama",
        f"Kategori '{top_c['category']}' adalah penyumbang revenue terbesar: {fmt.rp_short(top_c['revenue'])} ({fmt.pct(top_c['share'])}).")
    daily = M.timeseries(df, "D", ctx.start, ctx.end)
    peak = daily.loc[daily["revenue"].idxmax()]
    add("summary", "info", "Hari puncak",
        f"Revenue harian tertinggi terjadi pada {peak['period']:%d %b %Y} ({fmt.rp(peak['revenue'])}).")

    # -------------------------------------------------------- tren bulanan / jendela
    win = _windows(ctx)
    status = None
    if win:
        (la, da, na), (lb, db, nb) = win
        ra, rb = da["revenue"].sum() / na, db["revenue"].sum() / nb
        ch = M.pct_change(rb, ra)
        if ch is not None:
            status = ch
            txt = (f"Rata-rata revenue per hari {lb}: {fmt.rp_short(rb)} vs {la}: {fmt.rp_short(ra)} ({fmt.pct(ch, sign=True)}).")
            if ch >= TREND_THRESHOLD:
                add("pos", "pos", "Revenue harian meningkat", txt)
            elif ch <= -TREND_THRESHOLD:
                add("neg", "neg", "Revenue harian menurun", txt)
            else:
                add("summary", "info", "Revenue harian relatif stabil", txt)
        # margin antar jendela
        if has_profit:
            ma = da["profit"].sum() / da["revenue"].sum() * 100 if da["revenue"].sum() else None
            mb = db["profit"].sum() / db["revenue"].sum() * 100 if db["revenue"].sum() else None
            if ma is not None and mb is not None and abs(mb - ma) >= 1.0:
                sec, kd = ("pos", "pos") if mb > ma else ("neg", "neg")
                add(sec, kd, "Margin naik" if mb > ma else "Margin turun",
                    f"Margin {lb} {fmt.pct(mb)} vs {fmt.pct(ma)} pada {la} ({fmt.num(mb - ma, 1)} poin).")

        # pergerakan produk
        pa = da.groupby("product")["revenue"].sum() / na
        pb = db.groupby("product")["revenue"].sum() / nb
        mv = pd.concat([pa.rename("a"), pb.rename("b")], axis=1).fillna(0)
        mv["d"] = mv["b"] - mv["a"]
        mv = mv[(mv["a"] + mv["b"]) > 0]
        total_rpd = (ra + rb) / 2
        mv = mv[(mv[["a", "b"]].max(axis=1)) >= 0.01 * total_rpd]  # abaikan produk sangat kecil
        for p, r in mv.sort_values("d", ascending=False).head(3).iterrows():
            if r["d"] > 0:
                pc = f" ({fmt.pct((r['b'] / r['a'] - 1) * 100, sign=True)})" if r["a"] > 0 else " (produk baru di jendela ini)"
                add("pos", "pos", f"{p} naik",
                    f"Revenue per hari {fmt.rp_short(r['b'])} pada {lb} vs {fmt.rp_short(r['a'])} pada {la}{pc}.")
        for p, r in mv.sort_values("d").head(3).iterrows():
            if r["d"] < 0:
                pc = f" ({fmt.pct((r['b'] / r['a'] - 1) * 100, sign=True)})" if r["a"] > 0 else ""
                add("neg", "neg", f"{p} turun",
                    f"Revenue per hari {fmt.rp_short(r['b'])} pada {lb} vs {fmt.rp_short(r['a'])} pada {la}{pc}.")
    else:
        add("summary", "info", "Tren belum dapat dinilai", "Rentang filter terlalu pendek (< 14 hari) untuk membandingkan tren secara bermakna.")

    # ----------------------------------------------------------------- konsentrasi
    if len(prod) >= 5:
        cum = prod["revenue"].cumsum() / prod["revenue"].sum()
        n80 = int((cum < 0.8).sum() + 1)
        add("summary", "info", "Konsentrasi produk",
            f"{n80} dari {len(prod)} produk ({fmt.pct(n80 / len(prod) * 100, 0)}) menyumbang 80% revenue.")
        tail = prod[prod["share"] < 1.0]
        if len(tail) >= 3:
            add("rec", "rec", "Tinjau produk berkontribusi kecil",
                f"{len(tail)} produk masing-masing menyumbang < 1% revenue (total {fmt.pct(tail['share'].sum())}). "
                f"Evaluasi apakah perlu dipromosikan, digabung dalam paket, atau dikeluarkan dari menu: {', '.join(tail['product'].head(6))}"
                f"{'…' if len(tail) > 6 else ''}.")
        top3 = prod.head(3)
        add("rec", "rec", "Jaga ketersediaan produk andalan",
            f"Tiga produk teratas ({', '.join(top3['product'])}) menyumbang {fmt.pct(top3['share'].sum())} revenue — pastikan stok bahan baku dan kualitas konsisten.")

    # ----------------------------------------------------------------------- margin
    zero_cost = ctx.clean.flags.get("zero_cost_products", [])
    if has_profit:
        pm = prod[~prod["product"].isin(zero_cost)].dropna(subset=["margin"])
        overall = k["margin"]
        low = pm[(pm["margin"] < overall - 10) & (pm["share"] >= 2)].sort_values("revenue", ascending=False).head(3)
        for _, r in low.iterrows():
            add("neg", "neg", f"Margin {r['product']} rendah",
                f"Margin {fmt.pct(r['margin'])} (rata-rata {fmt.pct(overall)}) padahal menyumbang {fmt.pct(r['share'])} revenue.")
        if len(low):
            add("rec", "rec", "Tinjau harga / HPP produk bermargin rendah",
                f"Pertimbangkan penyesuaian harga jual, resep, atau pemasok untuk: {', '.join(low['product'])}.")
        med_q = pm["qty"].median()
        hi = pm[(pm["margin"] >= overall + 5) & (pm["qty"] <= med_q)].sort_values("margin", ascending=False).head(3)
        if len(hi):
            add("rec", "rec", "Dorong produk bermargin tinggi tetapi volume rendah",
                f"{', '.join(hi['product'])} bermargin di atas rata-rata ({fmt.pct(overall)}) namun terjual di bawah median ({fmt.num(med_q)} unit). "
                f"Promosi atau penempatan menu yang lebih menonjol berpotensi menaikkan profit.")
        cm = cat.dropna(subset=["margin"])
        if len(cm) >= 2:
            b, w = cm.sort_values("margin").iloc[-1], cm.sort_values("margin").iloc[0]
            add("summary", "info", "Margin antar kategori",
                f"Margin tertinggi: {b['category']} ({fmt.pct(b['margin'])}); terendah: {w['category']} ({fmt.pct(w['margin'])}).")
    if zero_cost:
        add("neg", "neg", "Kualitas data: biaya 0",
            f"Produk dengan biaya (HPP) = 0 pada data: {', '.join(zero_cost)}. Margin produk ini tampak 100% dan menaikkan margin total; "
            f"lengkapi data HPP agar analisis profit akurat.")

    # ------------------------------------------------------------------ hari dalam minggu
    if n_days >= 14:
        w = M.weekday_summary(df, ctx.start, ctx.end).sort_values("revenue_avg")
        if len(w) >= 3:
            lo, hi_ = w.iloc[0], w.iloc[-1]
            gap = M.pct_change(lo["revenue_avg"], hi_["revenue_avg"])
            add("summary", "info", "Pola hari dalam seminggu",
                f"Hari terkuat: {C.DAY_ID[int(hi_['weekday'])]} ({fmt.rp_short(hi_['revenue_avg'])}/hari); terlemah: "
                f"{C.DAY_ID[int(lo['weekday'])]} ({fmt.rp_short(lo['revenue_avg'])}/hari, {fmt.pct(gap, sign=True)} dibanding hari terkuat).")
            if gap is not None and gap <= -15:
                add("rec", "rec", f"Dongkrak hari {C.DAY_ID[int(lo['weekday'])]}",
                    f"Revenue harian rata-rata hari {C.DAY_ID[int(lo['weekday'])]} paling rendah. Pertimbangkan promo khusus hari tersebut atau penyesuaian jadwal staf dan stok.")

    # ----------------------------------------------------------------------- cross-sell
    r = ctx.rules
    if r is not None and not r.empty:
        names = set(df["product"].unique())
        def inside(row):
            items = [x.strip() for x in row["Antecedent"].split(",")] + [row["Consequent"]]
            return all(i in names for i in items)
        rr = r[r.apply(inside, axis=1)]
        top = rr[(rr["confidence"] >= 0.7) & (rr["support"] >= 0.1)].sort_values(["lift", "confidence"], ascending=False).head(3)
        for _, row in top.iterrows():
            add("rec", "rec", f"Paket cross-sell: {row['Antecedent']} → {row['Consequent']}",
                f"Aturan asosiasi: confidence {fmt.pct(row['confidence'] * 100)}, lift {fmt.num(row['lift'], 2)}, support {fmt.pct(row['support'] * 100)}. "
                f"Pertimbangkan bundling atau rekomendasi tambahan '{row['Consequent']}' saat '{row['Antecedent']}' dipesan.")

    # ---------------------------------------------------------------- keterbatasan data
    if not ctx.has_order_id:
        add("summary", "info", "Catatan definisi order",
            "Jumlah order dijumlahkan per produk (satu struk berisi beberapa produk terhitung beberapa kali), jadi bukan jumlah struk unik.")

    out["_status"] = status
    return out


def flatten(ins: dict) -> pd.DataFrame:
    labels = {"summary": "Ringkasan", "pos": "Tren positif", "neg": "Perlu perhatian", "rec": "Rekomendasi"}
    rows = [{"Kategori": labels[s], "Judul": i["title"], "Penjelasan": i["body"]} for s in labels for i in ins.get(s, [])]
    return pd.DataFrame(rows)
