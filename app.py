"""Buana Coffee BI — jalankan dengan:  streamlit run app.py"""
import os

import streamlit as st

from core import config as C
from core import state, styles
from core.filters import build_context
from views import data_mgmt, insights, overview, products, revenue, sales

st.set_page_config(page_title=f"{C.APP_NAME}", page_icon="☕", layout="wide", initial_sidebar_state="auto")
styles.inject()

logo = os.path.join(os.path.dirname(__file__), "assets", "logo.svg")
if os.path.exists(logo):
    st.logo(logo, size="large")

state.init()

PAGES = [
    st.Page(overview.render, title="Overview", icon=":material/dashboard:", url_path="overview", default=True),
    st.Page(sales.render, title="Sales Analytics", icon=":material/show_chart:", url_path="sales"),
    st.Page(revenue.render, title="Revenue Analytics", icon=":material/payments:", url_path="revenue"),
    st.Page(products.render, title="Product Analytics", icon=":material/local_cafe:", url_path="products"),
    st.Page(insights.render, title="Business Insights", icon=":material/lightbulb:", url_path="insights"),
    st.Page(data_mgmt.render, title="Data Management", icon=":material/database:", url_path="data"),
]
nav = st.navigation(PAGES)

res = state.get_clean()
ctx = build_context(res)
if ctx is None:
    data_mgmt.render_recovery(res)
    st.stop()

st.session_state["ctx"] = ctx
with st.sidebar:
    st.markdown(f'<div class="side-foot">Sumber: {ctx.source}<br>Rentang data: {ctx.data_min:%d %b %Y} – {ctx.data_max:%d %b %Y}<br>'
                f'{"<b>MODE DEMO</b> — data dummy" if ctx.is_demo else "Data aktual"}</div>', unsafe_allow_html=True)

if ctx.df.empty:
    st.warning("Tidak ada data pada kombinasi filter ini. Ubah atau reset filter di sidebar.")
    st.stop()

nav.run()
