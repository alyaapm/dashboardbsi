"""Tema visual Sistem Pelaporan Harian BSI Area Yogyakarta."""
from pathlib import Path
import base64
import streamlit as st
import plotly.graph_objects as go
import plotly.io as pio

TEAL = "#009B9B"
TEAL_DARK = "#08777A"
TEAL_DEEP = "#064C50"
TEAL_LIGHT = "#E8F5F4"
GOLD = "#E9B344"
GOLD_LIGHT = "#FFF6E2"
INK = "#183B40"
MUTED = "#71868A"
BG = "#F4F8F8"
WHITE = "#FFFFFF"
BORDER = "#E2ECEB"
FONT = "Inter, Segoe UI, Arial, sans-serif"

pio.templates["acfm"] = go.layout.Template(layout=dict(
    colorway=[TEAL, GOLD, TEAL_DARK, "#75C8C2", "#D49A2A", "#9BCFCB"],
    font=dict(family=FONT, color=INK, size=12),
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    margin=dict(l=18, r=18, t=58, b=28),
    xaxis=dict(gridcolor="#EAF0F0", zeroline=False, linecolor=BORDER),
    yaxis=dict(gridcolor="#EAF0F0", zeroline=False, linecolor=BORDER),
    title=dict(font=dict(size=16, color=TEAL_DEEP), x=0.02, xanchor="left"),
    legend=dict(orientation="h", y=-0.22, x=0),
    hoverlabel=dict(bgcolor=WHITE, font_color=INK, bordercolor=BORDER),
))
pio.templates.default = "acfm"

CSS = f"""
<style>
.stApp {{ background:{BG}; font-family:{FONT}; color:{INK}; }}
#MainMenu, footer {{ visibility:hidden; }}
header[data-testid="stHeader"] {{ background:transparent; }}
.block-container {{ max-width:1460px; padding:1.5rem 2.4rem 3rem; }}
h1,h2,h3 {{ color:{TEAL_DEEP}; font-weight:760; letter-spacing:-.35px; }}
h1 {{ font-size:1.85rem; }} h2 {{ font-size:1.35rem; }} h3 {{ font-size:1.08rem; }}
.brand-header {{ display:flex; align-items:center; justify-content:space-between; gap:18px; background:{WHITE}; border:1px solid {BORDER}; border-radius:18px; padding:14px 22px; margin:0 0 24px; box-shadow:0 5px 20px rgba(4,76,80,.045); }}
.brand-left {{ display:flex; align-items:center; gap:16px; min-width:0; }}
.brand-logo {{ width:58px; height:48px; object-fit:contain; }}
.brand-mark {{ color:{TEAL}; font-size:2rem; font-weight:850; letter-spacing:-2px; line-height:1; min-width:58px; }}
.brand-title {{ font-size:1rem; line-height:1.3; font-weight:850; color:{TEAL_DEEP}; }}
.brand-subtitle {{ font-size:.78rem; color:{MUTED}; margin-top:4px; }}
.brand-chip {{ background:{TEAL_LIGHT}; color:{TEAL_DARK}; padding:8px 13px; border-radius:30px; font-size:.72rem; font-weight:800; white-space:nowrap; }}
.login-intro {{ max-width:720px; margin:42px auto 28px; text-align:center; }}
.login-intro .eyebrow {{ color:{TEAL}; font-size:.72rem; font-weight:850; letter-spacing:1.6px; margin-bottom:12px; }}
.login-intro h1 {{ font-size:2.05rem; margin:0 0 10px; }}
.login-intro p {{ color:{MUTED}; font-size:.96rem; margin:0 auto 16px; max-width:570px; }}
.branding-note {{ display:inline-block; color:#8B681C; background:{GOLD_LIGHT}; border:1px solid #F4E4BC; border-radius:30px; padding:6px 12px; font-size:.66rem; font-weight:800; letter-spacing:.7px; }}
[data-testid="stVerticalBlockBorderWrapper"] {{ background:{WHITE}; border:1px solid {BORDER}; border-radius:20px; box-shadow:0 15px 38px rgba(4,76,80,.07); }}
.login-card-title {{ color:{TEAL_DEEP}; font-size:1.35rem; font-weight:850; margin:2px 0 3px; }}
.login-card-subtitle {{ color:{MUTED}; font-size:.82rem; margin-bottom:18px; }}
.login-footer {{ text-align:center; color:#91A2A3; font-size:.72rem; margin:25px 0 0; }}
.login-footer span {{ color:{GOLD}; padding:0 6px; }}
.hero {{ background:linear-gradient(112deg,{TEAL_DEEP} 0%,{TEAL_DARK} 58%,{TEAL} 100%); border-radius:20px; padding:26px 30px; margin:4px 0 25px; color:white; position:relative; overflow:hidden; box-shadow:0 12px 28px rgba(0,109,112,.14); }}
.hero:before {{ content:""; position:absolute; width:240px; height:240px; border:1px solid rgba(255,255,255,.14); border-radius:50%; right:-60px; top:-125px; }}
.hero:after {{ content:""; position:absolute; width:155px; height:155px; background:rgba(233,179,68,.14); border-radius:50%; right:105px; bottom:-118px; }}
.hero h1 {{ color:white; font-size:1.72rem; margin:0; position:relative; z-index:1; }}
.hero p {{ color:rgba(255,255,255,.84); font-size:.9rem; margin:8px 0 0; position:relative; z-index:1; }}
.hero-label {{ display:inline-block; color:{GOLD}; background:rgba(255,255,255,.14); border-radius:6px; padding:5px 10px; margin-bottom:12px; font-size:.68rem; font-weight:850; letter-spacing:1.1px; position:relative; z-index:1; }}
.section-heading {{ font-size:1.03rem; font-weight:850; color:{TEAL_DEEP}; margin:22px 0 12px; }}
[data-testid="stSidebar"] {{ background:linear-gradient(180deg,{TEAL_DEEP},#086D70 72%,{TEAL_DARK}); border-right:1px solid rgba(255,255,255,.08); }}
[data-testid="stSidebar"] * {{ color:#fff; }}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {{ color:rgba(255,255,255,.78); }}
[data-testid="stSidebar"] div[role="radiogroup"] {{ gap:5px; }}
[data-testid="stSidebar"] div[role="radiogroup"] label {{ padding:9px 12px; border-radius:10px; }}
[data-testid="stSidebar"] div[role="radiogroup"] label:hover {{ background:rgba(255,255,255,.12); }}
[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) {{ background:rgba(255,255,255,.18); box-shadow:inset 4px 0 0 {GOLD}; font-weight:750; }}
[data-testid="stSidebar"] .stButton button {{ width:100%; background:rgba(255,255,255,.13); color:#fff; border:1px solid rgba(255,255,255,.28); }}
[data-testid="stMetric"] {{ background:{WHITE}; border:1px solid {BORDER}; border-top:3px solid {TEAL}; border-radius:15px; padding:16px 18px; box-shadow:0 5px 16px rgba(4,76,80,.045); }}
[data-testid="stMetricLabel"] {{ color:{MUTED}; font-weight:650; font-size:.8rem; }}
[data-testid="stMetricValue"] {{ color:{TEAL_DEEP}; font-weight:850; font-size:1.55rem; }}
[data-testid="stPlotlyChart"], [data-testid="stForm"] {{ background:{WHITE}; border:1px solid {BORDER}; border-radius:16px; padding:12px; box-shadow:0 5px 16px rgba(4,76,80,.04); }}
[data-testid="stForm"] {{ padding:20px; }}
[data-testid="stDataFrame"] {{ border:1px solid {BORDER}; border-radius:13px; overflow:hidden; }}
.stTextInput input,.stNumberInput input,.stDateInput input,.stTextArea textarea {{ border-radius:10px; border-color:{BORDER}; background:#FCFEFE; }}
.stTextInput input:focus,.stNumberInput input:focus,.stTextArea textarea:focus {{ border-color:{TEAL}; box-shadow:0 0 0 1px {TEAL}; }}
.stButton button,.stDownloadButton button,[data-testid="stFormSubmitButton"] button {{ background:{TEAL}; color:#fff; border:0; border-radius:10px; padding:9px 17px; font-weight:750; transition:.18s ease; }}
.stButton button:hover,.stDownloadButton button:hover,[data-testid="stFormSubmitButton"] button:hover {{ background:{TEAL_DEEP}; color:#fff; transform:translateY(-1px); box-shadow:0 5px 13px rgba(0,109,112,.16); }}
hr {{ border-color:{BORDER}; margin:20px 0; }}
.pwrap {{ margin:12px 0 22px; background:{WHITE}; padding:17px 19px; border-radius:14px; border:1px solid {BORDER}; }}
.pbar {{ height:12px; background:{TEAL_LIGHT}; border-radius:40px; overflow:hidden; }}
.pfill {{ height:100%; border-radius:40px; background:linear-gradient(90deg,{TEAL_DARK},#39C3BC); transition:width .4s ease; }}
.plabel {{ display:flex; justify-content:space-between; gap:12px; margin-top:10px; color:{MUTED}; font-size:.8rem; }}
.plabel b {{ color:{TEAL_DARK}; }}
@media(max-width:768px) {{ .block-container {{ padding:1rem 1rem 2rem; }} .brand-header {{ padding:12px 14px; }} .brand-chip {{ display:none; }} .login-intro {{ margin:28px auto 22px; }} .login-intro h1 {{ font-size:1.55rem; }} .hero {{ padding:22px; }} .hero h1 {{ font-size:1.35rem; }} [data-testid="stMetricValue"] {{ font-size:1.2rem; }} }}
</style>
"""

def inject():
    st.markdown(CSS, unsafe_allow_html=True)

def brand_header():
    logo_path = Path(__file__).resolve().parents[2] / "assets" / "logo_bsi.png"
    if logo_path.exists():
        encoded = base64.b64encode(logo_path.read_bytes()).decode("ascii")
        logo_html = f'<img class="brand-logo" src="data:image/png;base64,{encoded}" />'
    else:
        logo_html = '<div class="brand-mark">BSI</div>'
    st.markdown(
        f'<div class="brand-header"><div class="brand-left">{logo_html}<div><div class="brand-title">BSI AREA YOGYAKARTA</div><div class="brand-subtitle">Sistem Monitoring dan Pelaporan Deal Nasabah Harian</div></div></div><div class="brand-chip">REPORTING & MONITORING SYSTEM</div></div>',
        unsafe_allow_html=True,
    )

def hero(title, subtitle=""):
    st.markdown(
        f'<div class="hero"><div class="hero-label">PERFORMANCE MONITORING</div><h1>{title}</h1><p>{subtitle}</p></div>',
        unsafe_allow_html=True,
    )

def section_heading(title):
    st.markdown(f'<div class="section-heading">{title}</div>', unsafe_allow_html=True)

def progress(value, label=""):
    pct = max(0.0, min(float(value), 100.0))
    st.markdown(
        f'<div class="pwrap"><div class="pbar"><div class="pfill" style="width:{pct}%"></div></div><div class="plabel"><span>{label}</span><b>{float(value):.2f}%</b></div></div>',
        unsafe_allow_html=True,
    )
