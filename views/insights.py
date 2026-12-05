import streamlit as st

from core import fmt, insights as I
from core.components import card, insight, note, page_header
from ._common import get_ctx


def render():
    ctx = get_ctx()
    page_header("Business Insights", "Ringkasan kondisi, tren positif/negatif, dan rekomendasi — dihasilkan otomatis dari data terfilter", ctx)
    res = I.generate(ctx)
    status = res.get("_status")

    if status is None:
        note("<b>Status bisnis:</b> belum dapat dinilai (rentang data terlalu pendek untuk membandingkan tren).", "info")
    elif status >= I.TREND_THRESHOLD:
        note(f"<b>Status bisnis: tumbuh.</b> Rata-rata revenue per hari naik {fmt.pct(status)} pada jendela terbaru dibanding sebelumnya.", "good")
    elif status <= -I.TREND_THRESHOLD:
        note(f"<b>Status bisnis: melambat.</b> Rata-rata revenue per hari turun {fmt.pct(abs(status))} pada jendela terbaru dibanding sebelumnya.", "warn")
    else:
        note(f"<b>Status bisnis: stabil.</b> Perubahan rata-rata revenue per hari {fmt.pct(status, sign=True)} (dalam ±{I.TREND_THRESHOLD:.0f}%).", "info")

    with card("Ringkasan Kondisi Bisnis"):
        for i in res["summary"]:
            insight(i["kind"], i["title"], i["body"])

    c1, c2 = st.columns(2)
    with c1:
        with card("Tren Positif"):
            if res["pos"]:
                for i in res["pos"]:
                    insight("pos", i["title"], i["body"])
            else:
                st.caption("Tidak ditemukan tren positif yang melewati ambang pada periode ini.")
    with c2:
        with card("Perlu Perhatian"):
            if res["neg"]:
                for i in res["neg"]:
                    insight("neg", i["title"], i["body"])
            else:
                st.caption("Tidak ditemukan tren negatif yang melewati ambang pada periode ini.")

    with card("Rekomendasi", "Disusun berdasarkan aturan pada data aktual (ambang & angka tercantum di tiap poin)"):
        if res["rec"]:
            for i in res["rec"]:
                insight("rec", i["title"], i["body"])
        else:
            st.caption("Belum ada rekomendasi untuk kombinasi filter ini.")
    st.caption(f"Ambang tren: perubahan ≥ {I.TREND_THRESHOLD:.0f}% dianggap bermakna. Insight berubah mengikuti filter global. "
               "Rekomendasi bersifat indikatif dan perlu dikonfirmasi dengan konteks operasional.")
