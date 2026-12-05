import pandas as pd
import streamlit as st

from core import config as C
from core import export, fmt, insights as I
from core import state
from core.cleaning import CleanOptions
from core.components import card, note, page_header
from core.data_loader import build_demo, excel_sheets, load_rules, read_table
from ._common import get_ctx


def render():
    ctx = get_ctx()
    page_header("Data Management", "Unggah dataset, petakan kolom, bersihkan, jelajahi, dan unduh hasil analisis", ctx)
    t1, t2, t3, t4, t5 = st.tabs(["Unggah & Pemetaan", "Pratinjau & Pencarian", "Data Cleaning", "Aturan Asosiasi", "Unduh Hasil"])
    with t1:
        _upload(ctx.is_demo, ctx.clean.notes)
    with t2:
        _preview(ctx)
    with t3:
        _cleaning(ctx)
    with t4:
        _rules_tab(ctx)
    with t5:
        _download(ctx)


def _upload(is_demo, notes):
    ss = st.session_state
    with card("Unggah dataset penjualan", "CSV atau Excel (.xlsx). Dataset yang diunggah menggantikan data aktif di seluruh dashboard."):
        up = st.file_uploader("File dataset", type=["csv", "xlsx", "xls"], key="up_sales", label_visibility="collapsed")
        sheet = 0
        if up is not None and up.name.lower().endswith((".xlsx", ".xls")):
            sheets = excel_sheets(up)
            sheet = st.selectbox("Sheet", sheets) if len(sheets) > 1 else sheets[0]
        c1, c2 = st.columns([1, 1])
        if up is not None and c1.button("Gunakan dataset ini", type="primary", width="stretch"):
            try:
                raw = read_table(up, up.name, sheet)
                if raw.empty:
                    raise ValueError("File kosong.")
                state.set_sales(raw, up.name, is_demo=False)
                st.rerun()
            except Exception as e:  # noqa: BLE001
                st.error(f"Gagal membaca file: {e}")
        if c2.button("Muat data DEMO (dummy)", width="stretch"):
            state.set_sales(build_demo(), "Data DEMO (dummy)", is_demo=True)
            st.rerun()
        if is_demo:
            note("Anda sedang memakai <b>data DEMO</b> (dummy) — angka pada dashboard bukan data nyata.", "warn")

    raw = ss["sales_raw"]
    with card("Pemetaan kolom", "Dideteksi otomatis; ubah bila ada yang keliru. Kolom bertanda * wajib."):
        opts = ["— tidak ada —"] + list(raw.columns)
        new_map = {}
        cols = st.columns(2)
        for i, (key, (label, req)) in enumerate(C.SCHEMA.items()):
            cur = ss["mapping"].get(key)
            idx = opts.index(cur) if cur in opts else 0
            with cols[i % 2]:
                v = st.selectbox(f"{label}{' *' if req else ''}", opts, index=idx, key=f"map_{ss['dataset_id']}_{key}")
            new_map[key] = None if v == "— tidak ada —" else v
        used = [v for v in new_map.values() if v]
        if len(used) != len(set(used)):
            st.warning("Satu kolom dipakai untuk lebih dari satu peran. Pastikan pemetaan sudah benar.")
        ss["mapping"] = new_map
    for n in notes:
        st.caption("ℹ️ " + n)


def _preview(ctx):
    ss = st.session_state
    df = ctx.clean.df
    t_raw, t_clean = st.tabs(["Data bersih (dipakai dashboard)", "Data mentah (sesuai file)"])
    with t_raw:
        c1, c2, c3 = st.columns([2, 1, 1])
        q = c1.text_input("Cari (produk, kategori, pelanggan, …)", key="dm_q", placeholder="ketik kata kunci")
        only_f = c2.toggle("Hanya yang lolos filter global", value=True, key="dm_only")
        n = c3.number_input("Baris ditampilkan", 10, 5000, 200, 10, key="dm_n")
        d = ctx.df if only_f else df
        if q:
            mask = d.select_dtypes(include=["object", "string"]).apply(lambda s: s.astype(str).str.contains(q, case=False, regex=False)).any(axis=1)
            d = d[mask]
        show = d.drop(columns=["month", "weekday", "week"], errors="ignore")
        st.caption(f"{fmt.num(len(d))} baris cocok · menampilkan {fmt.num(min(len(d), n))}")
        st.dataframe(show.head(int(n)), hide_index=True, width="stretch", height=420)
        st.download_button("Unduh hasil filter (CSV)", export.csv_bytes(show), "data_terfilter.csv", "text/csv")
    with t_clean:
        raw = ss["sales_raw"]
        st.caption(f"{fmt.num(len(raw))} baris × {len(raw.columns)} kolom — {ss['sales_name']}")
        st.dataframe(raw.head(300), hide_index=True, width="stretch", height=420)


def _cleaning(ctx):
    ss = st.session_state
    o: CleanOptions = ss["clean_opts"]
    with card("Opsi pembersihan", "Setiap langkah dilaporkan; tidak ada perubahan yang dilakukan diam-diam."):
        c1, c2 = st.columns(2)
        new = CleanOptions(
            strip_text=c1.checkbox("Rapikan spasi pada teks", o.strip_text),
            drop_duplicates=c1.checkbox("Hapus baris duplikat", o.drop_duplicates),
            drop_invalid_qty=c1.checkbox("Buang qty ≤ 0 / revenue negatif", o.drop_invalid_qty),
            fill_category=c2.checkbox("Isi kategori kosong dengan 'Tanpa Kategori'", o.fill_category),
            drop_missing_core=c2.checkbox("Buang baris dengan tanggal/produk/qty/revenue kosong", o.drop_missing_core),
        )
        if new.key() != o.key():
            ss["clean_opts"] = new
            st.rerun()
    with card("Laporan cleaning"):
        rep = pd.DataFrame(ctx.clean.report, columns=["Langkah", "Jumlah baris"])
        st.dataframe(rep, hide_index=True, width="stretch")
        zc = ctx.clean.flags.get("zero_cost_products", [])
        if zc:
            st.warning(f"Produk dengan biaya (HPP) = 0: {', '.join(zc)}. Tidak dihapus, tetapi margin produk ini tidak realistis.")
        for n in ctx.clean.notes:
            st.caption("ℹ️ " + n)
        df = ctx.clean.df
        miss = df.isna().sum()
        miss = miss[miss > 0]
        if len(miss):
            st.markdown("**Nilai kosong tersisa**")
            st.dataframe(miss.rename("Jumlah").reset_index().rename(columns={"index": "Kolom"}), hide_index=True)


def _rules_tab(ctx):
    ss = st.session_state
    with card("Aturan asosiasi (cross-sell)", "CSV dengan kolom Antecedent, Consequent, support, confidence, lift — atau kolom 'Aturan Asosiasi' berformat 'A, B → C'."):
        up = st.file_uploader("File aturan", type=["csv", "xlsx"], key="up_rules", label_visibility="collapsed")
        if up is not None and st.button("Gunakan aturan ini", type="primary"):
            try:
                state.set_rules(load_rules(up, up.name), up.name)
                st.rerun()
            except Exception as e:  # noqa: BLE001
                st.error(f"Gagal membaca aturan: {e}")
        r = ss.get("rules")
        if r is not None:
            st.success(f"Aturan aktif: {ss.get('rules_name')} — {len(r)} aturan.")
        else:
            st.info("Belum ada aturan asosiasi.")


def _download(ctx):
    ins = I.generate(ctx)
    with card("Unduh hasil analisis", "Mengikuti filter global yang sedang aktif."):
        st.markdown("Berkas Excel berisi: ringkasan KPI, tabel bulanan & harian, ringkasan kategori & produk, insight, dan data terfilter.")
        xl = export.analysis_excel(ctx, ins)
        c1, c2, c3 = st.columns(3)
        c1.download_button("Unduh analisis (Excel)", xl, "hasil_analisis_buana_coffee.xlsx",
                           "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", type="primary", width="stretch")
        c2.download_button("Unduh data bersih (CSV)", export.csv_bytes(ctx.df.drop(columns=["month", "weekday", "week"], errors="ignore")),
                           "data_bersih.csv", "text/csv", width="stretch")
        c3.download_button("Unduh insight (CSV)", export.csv_bytes(I.flatten(ins)), "insight.csv", "text/csv", width="stretch")


def render_recovery(res):
    """Dipakai saat dataset belum valid (mis. kolom wajib belum dipetakan)."""
    st.markdown('<div class="topbar"><div><h1>Data Management</h1><p>Dataset belum dapat dipakai — periksa pemetaan kolom atau unggah dataset lain</p></div></div>',
                unsafe_allow_html=True)
    note("<b>Dashboard belum bisa ditampilkan.</b> " + " ".join(res.notes or ["Tidak ada baris data valid setelah cleaning."]), "warn")
    _upload(st.session_state.get("is_demo", False), res.notes)
