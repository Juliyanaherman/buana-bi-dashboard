"""CSS global: tema enterprise terang (navy / putih / abu-abu)."""
import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
:root{--navy:#0B2545;--navy2:#13315C;--blue:#2F6DB5;--grey:#8A94A6;--line:#E3E8F0;--bg:#F4F6FA;--text:#1B2638;--pos:#1E8E5A;--neg:#C8453B;}
html, body, [class*="css"], .stApp, [data-testid="stMarkdownContainer"], button, input, textarea{font-family:'Inter','Segoe UI',system-ui,-apple-system,sans-serif !important;}
.stApp{background:var(--bg);color:var(--text);}
[data-testid="stHeader"]{background:transparent;height:0;}
#MainMenu, footer, [data-testid="stAppDeployButton"], [data-testid="stMainMenu"]{display:none !important;}
.block-container{padding:1.1rem 2rem 3rem 2rem;max-width:1500px;}
@media (max-width:760px){.block-container{padding:3.2rem 1rem 2rem 1rem;}}

/* sidebar */
[data-testid="stSidebar"]{background:#FFFFFF;border-right:1px solid var(--line);}
[data-testid="stSidebar"] .block-container{padding-top:1rem;}
[data-testid="stSidebarNav"] a, [data-testid="stSidebarNavLink"]{border-radius:10px;font-weight:500;color:#2B3A55;}
[data-testid="stSidebarNavLink"][aria-current="page"]{background:var(--navy);color:#fff !important;}
[data-testid="stSidebarNavLink"][aria-current="page"] *{color:#fff !important;}
[data-testid="stSidebarNavLink"]:hover{background:#EEF2F8;}
.side-title{font-size:.72rem;letter-spacing:.12em;text-transform:uppercase;color:var(--grey);font-weight:600;margin:.4rem 0 .6rem;}
.side-foot{font-size:.74rem;color:var(--grey);line-height:1.5;margin-top:1rem;border-top:1px solid var(--line);padding-top:.8rem;}

/* header atas */
.topbar{display:flex;justify-content:space-between;align-items:center;gap:1rem;flex-wrap:wrap;
  background:linear-gradient(120deg,var(--navy) 0%,var(--navy2) 100%);color:#fff;border-radius:16px;padding:1.1rem 1.5rem;margin-bottom:1.1rem;
  box-shadow:0 6px 20px rgba(11,37,69,.18);}
.topbar h1{font-size:1.45rem;font-weight:700;margin:0;color:#fff;letter-spacing:-.01em;padding:0;}
.topbar p{margin:.2rem 0 0;font-size:.86rem;color:#C5D2E6;}
.chips{display:flex;gap:.5rem;flex-wrap:wrap;align-items:center;}
.chip{display:inline-flex;align-items:center;gap:.35rem;font-size:.76rem;font-weight:500;padding:.3rem .7rem;border-radius:999px;background:rgba(255,255,255,.12);color:#E8EEF8;border:1px solid rgba(255,255,255,.16);}
.chip.demo{background:#F4B740;color:#3A2A00;border-color:#F4B740;font-weight:700;letter-spacing:.06em;}
.chip.live{background:rgba(30,142,90,.25);border-color:rgba(120,220,170,.4);}

/* KPI */
.kpi-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:.9rem;margin-bottom:1.1rem;}
.kpi-grid.k6{grid-template-columns:repeat(3,1fr);}
@media (max-width:1000px){.kpi-grid.k6{grid-template-columns:repeat(2,1fr);}}
@media (max-width:560px){.kpi-grid.k6{grid-template-columns:1fr;}}
.kpi{background:#fff;border:1px solid var(--line);border-radius:14px;padding:1rem 1.15rem;position:relative;overflow:hidden;box-shadow:0 1px 2px rgba(11,37,69,.04);}
.kpi:before{content:"";position:absolute;left:0;top:0;bottom:0;width:4px;background:var(--navy);}
.kpi.na:before{background:#C5CCD8;}
.kpi-label{font-size:.76rem;font-weight:600;color:var(--grey);text-transform:uppercase;letter-spacing:.07em;}
.kpi-value{font-size:1.65rem;font-weight:700;color:var(--navy);margin:.3rem 0 .45rem;letter-spacing:-.02em;line-height:1.15;}
.kpi.na .kpi-value{color:#A3ADBD;}
.kpi-foot{display:flex;gap:.5rem;align-items:center;flex-wrap:wrap;font-size:.78rem;color:var(--grey);min-height:1.4rem;}
.delta{font-weight:600;padding:.1rem .5rem;border-radius:999px;font-size:.76rem;}
.delta.up{background:#E4F5EC;color:var(--pos);} .delta.down{background:#FBE9E7;color:var(--neg);} .delta.flat{background:#EEF1F6;color:#5B6679;}

/* kartu grafik */
div[class*="st-key-card"]{background:#fff;border:1px solid var(--line);border-radius:14px;padding:1rem 1.1rem .6rem;box-shadow:0 1px 2px rgba(11,37,69,.04);}
.card-title{font-size:.98rem;font-weight:600;color:var(--navy);margin:0;}
.card-sub{font-size:.78rem;color:var(--grey);margin:.1rem 0 .4rem;}

/* notice */
.note{border-radius:12px;padding:.8rem 1rem;font-size:.86rem;line-height:1.5;margin:.2rem 0 1rem;border:1px solid;}
.note.info{background:#EDF3FB;border-color:#CBDAF0;color:#1F3B63;}
.note.warn{background:#FFF6E3;border-color:#F1D79B;color:#6B4A07;}
.note.good{background:#E8F6EF;border-color:#BFE3D0;color:#14573A;}
.note b{font-weight:600;}

/* insight */
.ins{background:#fff;border:1px solid var(--line);border-left:4px solid var(--grey);border-radius:12px;padding:.8rem 1rem;margin-bottom:.65rem;}
.ins.pos{border-left-color:var(--pos);} .ins.neg{border-left-color:var(--neg);} .ins.rec{border-left-color:var(--blue);} .ins.info{border-left-color:var(--grey);}
.ins-t{font-weight:600;color:var(--navy);font-size:.92rem;margin-bottom:.15rem;}
.ins-b{font-size:.86rem;color:#3A465C;line-height:1.5;}
.ins-tag{font-size:.66rem;font-weight:700;letter-spacing:.08em;text-transform:uppercase;margin-right:.5rem;}
.ins.pos .ins-tag{color:var(--pos);} .ins.neg .ins-tag{color:var(--neg);} .ins.rec .ins-tag{color:var(--blue);} .ins.info .ins-tag{color:var(--grey);}

h2, h3{color:var(--navy);letter-spacing:-.01em;}
[data-testid="stTabs"] button{font-weight:500;}
[data-testid="stDataFrame"]{border:1px solid var(--line);border-radius:10px;}
.stDownloadButton button, .stButton button{border-radius:10px;font-weight:500;}
</style>
"""


def inject() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
