import time
from datetime import datetime, timedelta, date, timezone

import altair as alt
import pandas as pd
import pyotp
import requests
import streamlit as st
from SmartApi import SmartConnect

# ============================ PAGE CONFIG ============================
st.set_page_config(
    page_title="Option Candle & Pair Analyzer",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="auto",
)

# ============================== STYLING ==============================
st.markdown(
    """ <style> .block-container {padding-top: 1.3rem; padding-bottom: 3rem; max-width: 1400px;} #MainMenu, footer {visibility: hidden;} [data-testid="stSidebar"] {border-right: 1px solid rgba(128,128,128,.25);} [data-testid="stSidebar"] .stButton > button {width: 100%;} .hero {background: linear-gradient(120deg,#0b1f4d 0%,#1e3a8a 55%,#2563eb 100%); color:#fff; border-radius: 18px; padding: 22px 28px; margin-bottom: 18px; display:flex; justify-content:space-between; align-items:center; gap:16px; box-shadow: 0 10px 28px rgba(15,32,77,.28);} .hero h1 {font-size: 1.6rem; margin: 0; padding: 0; color:#fff; font-weight: 700; letter-spacing:-.01em;} .hero p {margin: 5px 0 0 0; color:#c7d6fe; font-size:.92rem;} .hero .chip {background: rgba(255,255,255,.14); border:1px solid rgba(255,255,255,.28); padding:6px 14px; border-radius:999px; font-size:.74rem; font-weight:600; letter-spacing:.07em; white-space:nowrap;} .kpi {border:1px solid rgba(128,128,128,.28); background: rgba(128,128,128,.07); border-radius:14px; padding:14px 16px; height:100%;} .kpi-l {font-size:.7rem; text-transform:uppercase; letter-spacing:.09em; opacity:.62; font-weight:600;} .kpi-v {font-size:1.45rem; font-weight:700; margin-top:3px; line-height:1.15;} .kpi-s {font-size:.78rem; opacity:.6; margin-top:3px;} .kpi.good {border-color: rgba(22,163,74,.55); background: rgba(22,163,74,.09);} .kpi.warn {border-color: rgba(217,119,6,.55); background: rgba(217,119,6,.09);} .verdict {border-radius:14px; padding:16px 20px; margin: 4px 0 16px 0; display:flex; gap:16px; align-items:center;} .verdict.hit {background: rgba(22,163,74,.10); border:1px solid rgba(22,163,74,.5);} .verdict.miss {background: rgba(217,119,6,.10); border:1px solid rgba(217,119,6,.5);} .verdict .big {font-size:2rem; font-weight:800; line-height:1;} .verdict .txt b {font-size:1rem;} .verdict .txt span {opacity:.7; font-size:.86rem;} .pairs {display:grid; grid-template-columns: repeat(auto-fill,minmax(min(290px,100%),1fr)); gap:14px;} .pair {border:1px solid rgba(128,128,128,.3); background: rgba(128,128,128,.06); border-radius:16px; padding:16px; border-left:5px solid #16a34a;} .pair-top {display:flex; align-items:center; gap:8px;} .tag {font-weight:700; font-size:.8rem; padding:4px 10px; border-radius:999px;} .tag.ce {color:#15803d; background: rgba(22,163,74,.14);} .tag.pe {color:#be185d; background: rgba(219,39,119,.14);} .score {margin-left:auto; font-size:1.6rem; font-weight:800; color:#15803d;} .score small {font-size:.8rem; opacity:.6; font-weight:600;} .pair-sub {font-size:.8rem; opacity:.65; margin:8px 0 10px 0;} .pair-grid {display:grid; grid-template-columns:1fr 1fr; gap:10px;} .pair-grid div {border:1px solid rgba(128,128,128,.25); border-radius:12px; padding:9px 12px; background: rgba(128,128,128,.05);} .pair-grid span {display:block; font-size:.66rem; text-transform:uppercase; letter-spacing:.08em; opacity:.6;} .pair-grid b {font-size:1.12rem;} .welcome {border:1px dashed rgba(128,128,128,.45); border-radius:16px; padding:34px 30px; text-align:center; margin-top:8px;} .welcome h3 {margin:0 0 8px 0;} .welcome p {opacity:.7; margin:0;} .section-title {font-size:.78rem; text-transform:uppercase; letter-spacing:.1em; opacity:.6; font-weight:700; margin: 18px 0 8px 0;} .stTabs [data-baseweb="tab"] {font-weight:600; padding: 10px 18px;} .small-note {font-size:.78rem; opacity:.6;} .only-mobile {display:none; margin-top:10px !important;} /* ===================== RESPONSIVE LAYOUT (phone / tablet / desktop) ===================== */ .hero {flex-wrap: wrap;} .hero > div:first-child {flex: 1 1 280px; min-width: 0;} .hero h1 {font-size: clamp(1.2rem, 1rem + 1.2vw, 1.6rem);} .hero p {overflow-wrap: anywhere;} .kpi-v {font-size: clamp(1.1rem, .9rem + .9vw, 1.45rem); overflow-wrap: anywhere;} .kpi {margin-bottom: 1rem;} /* offsets Streamlit's negative markdown margin so wrapped card rows do not touch */ .block-container [data-testid="stHorizontalBlock"] {flex-wrap: wrap !important; row-gap: .75rem !important; column-gap: .75rem !important;} .block-container [data-testid="stHorizontalBlock"] > [data-testid="stColumn"], .block-container [data-testid="stHorizontalBlock"] > [data-testid="column"] {min-width: 0 !important;} [data-testid="stSidebar"] [data-testid="stElementContainer"], [data-testid="stSidebar"] [data-testid="stButton"], [data-testid="stSidebar"] [data-testid="stButton"] > button, [data-testid="stSidebar"] .stButton > button {width: 100% !important;} [data-testid="stDataFrame"] {max-width: 100%;} @media (max-width: 1000px) { /* tablet: 3 cards per row */ .block-container {padding-top: 4rem !important;} /* clear the fixed top bar / sidebar arrow */ .block-container [data-testid="stHorizontalBlock"] > [data-testid="stColumn"], .block-container [data-testid="stHorizontalBlock"] > [data-testid="column"] { flex: 1 1 calc(33.333% - .75rem) !important; width: calc(33.333% - .75rem) !important;} } @media (max-width: 768px) { /* phone / small tablet */ .block-container {padding: 4rem .75rem 3rem .75rem !important;} .hero {padding: 16px; border-radius: 14px; gap: 10px;} .hero p {font-size: .82rem;} .hero .chip {font-size: .62rem; padding: 4px 10px; white-space: normal;} .stTabs [data-baseweb="tab"] {padding: 8px 7px; font-size: .78rem;} .only-mobile {display:block;} .verdict {padding: 12px 14px; gap: 12px;} .verdict .big {font-size: 1.6rem;} .pair {padding: 13px;} .score {font-size: 1.35rem;} .pair-grid b {font-size: 1rem;} .kpi {padding: 12px 13px;} } @media (max-width: 640px) { /* phone: 2 cards per row */ .block-container [data-testid="stHorizontalBlock"] > [data-testid="stColumn"], .block-container [data-testid="stHorizontalBlock"] > [data-testid="column"] { flex: 1 1 calc(50% - .5rem) !important; width: calc(50% - .5rem) !important;} } @media (max-width: 340px) { /* very small phones: 1 per row */ .block-container [data-testid="stHorizontalBlock"] > [data-testid="stColumn"], .block-container [data-testid="stHorizontalBlock"] > [data-testid="column"] { flex: 1 1 100% !important; width: 100% !important;} } </style> """,
    unsafe_allow_html=True,
)

# ============================== SECRETS ==============================
try:
    API_KEY = st.secrets["angel"]["API_KEY"]
    CLIENT_CODE = st.secrets["angel"]["CLIENT_CODE"]
    PIN = st.secrets["angel"]["PIN"]
    TOTP_SECRET = st.secrets["angel"]["TOTP_SECRET"]
except Exception:
    st.error("Angel One credentials not found. Create `.streamlit/secrets.toml` (or paste into Streamlit "
             "Cloud → Settings → Secrets) with an `[angel]` section containing API_KEY, CLIENT_CODE, PIN "
             "and TOTP_SECRET. See `secrets.toml.example`.")
    st.stop()

# ============================== CONFIG ===============================
INDICES = {
    "NIFTY": dict(label="Nifty 50", venue="NSE · NFO", opt_exch="NFO", step=50,
                  hours=("09:15", "15:30"), session_open=(9, 15), default_strike=25000,
                  spot_exch="NSE", spot_token="99926000", spot_symbol="NIFTY"),
    "SENSEX": dict(label="Sensex", venue="BSE · BFO", opt_exch="BFO", step=100,
                   hours=("09:15", "15:30"), session_open=(9, 15), default_strike=82000,
                   spot_exch="BSE", spot_token="99919000", spot_symbol="SENSEX"),
    # MCX crude oil options (underlying = crude futures, so no spot index)
    "CRUDEOILM": dict(label="Crude Oil Mini", venue="MCX · 10 bbl", opt_exch="MCX", step=50,
                      itype="OPTFUT", hours=("09:00", "23:50"), session_open=(9, 0),
                      default_strike=8000, strike_floor=1000),
    "CRUDEOIL": dict(label="Crude Oil", venue="MCX · 100 bbl", opt_exch="MCX", step=50,
                     itype="OPTFUT", hours=("09:00", "23:50"), session_open=(9, 0),
                     default_strike=8000, strike_floor=1000),
}
# ADDED: India VIX for the Index tracker tab only (kept out of INDICES so the market dropdown is unchanged)
VIX_CFG = dict(label="India VIX", spot_exch="NSE", spot_token="99926017", spot_symbol="India VIX")
TRACKER_META = {**INDICES, "INDIAVIX": VIX_CFG}

IST = timezone(timedelta(hours=5, minutes=30))


def today_ist():
    return datetime.now(IST).date()


N_AROUND = 3                 # strikes on each side
CALL_DELAY = 1.2             # seconds between API calls (Angel rate-limits aggressively)
SCRIP_URL = "https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.json"


# ============================ CORE FUNCTIONS =========================
def login():
    smart = SmartConnect(api_key=API_KEY)
    res = smart.generateSession(CLIENT_CODE, PIN, pyotp.TOTP(TOTP_SECRET).now())
    if not res or not res.get("status"):
        raise RuntimeError(f"Login failed: {res}")
    return smart


def load_master():
    """Download Angel's instrument list once (cached 6 h) and keep only what we need."""
    df = pd.DataFrame(requests.get(SCRIP_URL, timeout=120).json())
    df = df[df["name"].isin(list(INDICES.keys())) & df["instrumenttype"].isin(["OPTIDX", "OPTFUT"])]
    return df[["token", "symbol", "name", "expiry", "strike", "exch_seg", "instrumenttype"]].copy()


if hasattr(st, "cache_data"):
    load_master = st.cache_data(ttl=6 * 3600, show_spinner=False)(load_master)
else:                                                  # very old Streamlit
    load_master = st.cache(ttl=6 * 3600, allow_output_mutation=True, show_spinner=False)(load_master)


def load_option_map(index_name, expiry_selection):
    """Return (expiry_date, {(strike, 'CE'/'PE'): (token, symbol)})."""
    df = load_master()
    cfg = INDICES[index_name]
    df = df[(df["instrumenttype"] == cfg.get("itype", "OPTIDX")) & (df["name"] == index_name)
            & (df["exch_seg"] == cfg["opt_exch"])].copy()
    df["expiry_d"] = pd.to_datetime(df["expiry"], format="%d%b%Y", errors="coerce").dt.date
    df = df[df["expiry_d"].notna()]
    df = df[df["expiry_d"] >= today_ist()]
    expiries = sorted(df["expiry_d"].unique())
    if not expiries:
        raise RuntimeError(f"No running expiries found for {index_name}")

    if expiry_selection == "Next" and len(expiries) > 1:
        expiry = expiries[1]
    else:
        expiry = expiries[0]

    df = df[df["expiry_d"] == expiry]
    df["strike_f"] = df["strike"].astype(float) / 100.0
    if cfg.get("strike_floor"):                       # some MCX rows are not scaled by 100
        df["strike_f"] = df["strike_f"].where(df["strike_f"] >= cfg["strike_floor"],
                                              df["strike"].astype(float))
    df["strike_f"] = df["strike_f"].round(2)
    df["otype"] = df["symbol"].str[-2:]
    cmap = {(r.strike_f, r.otype): (r.token, r.symbol) for r in df.itertuples()}
    return expiry, cmap


def fetch_candle(smart, exch, token, candle_start, session_open=(9, 15)):
    """Return dict of the 5-min candle starting at candle_start, else None."""
    frm = max(candle_start - timedelta(minutes=10),
              candle_start.replace(hour=session_open[0], minute=session_open[1]))
    params = {
        "exchange": exch,
        "symboltoken": token,
        "interval": "FIVE_MINUTE",
        "fromdate": frm.strftime("%Y-%m-%d %H:%M"),
        "todate": (candle_start + timedelta(minutes=5)).strftime("%Y-%m-%d %H:%M"),
    }
    for wait in (2, 4, 8):                            # retry with growing back-off
        try:
            res = smart.getCandleData(params)
        except Exception:
            time.sleep(wait)
            continue
        finally:
            time.sleep(CALL_DELAY)
        if res and res.get("status") and res.get("data") is not None:
            for ts, o, h, l, c, v in res["data"]:
                if datetime.fromisoformat(ts).replace(tzinfo=None) == candle_start:
                    return dict(open=o, high=h, low=l, close=c, volume=v)
            return None                               # no trade in that candle
        time.sleep(wait)
    return None


def compute_pairs(df):
    """ Compare EVERY CE strike with EVERY PE strike in df (same candle). ce_count = number of PE {O,H,L,C} lying inside [CE low, CE high] pe_count = number of CE {O,H,L,C} lying inside [PE low, PE high] total = ce_count + pe_count (max 8) """
    cols = ["open", "high", "low", "close"]
    ce_df = df[df["type"] == "CE"].dropna(subset=cols)
    pe_df = df[df["type"] == "PE"].dropna(subset=cols)

    results = []
    for c in ce_df.itertuples(index=False):
        c_vals = [c.open, c.high, c.low, c.close]
        for p in pe_df.itertuples(index=False):
            p_vals = [p.open, p.high, p.low, p.close]
            ce_cnt = sum(c.low <= v <= c.high for v in p_vals)   # PE values inside CE range
            pe_cnt = sum(p.low <= v <= p.high for v in c_vals)   # CE values inside PE range
            results.append(dict(
                ce_strike=c.strike, pe_strike=p.strike,
                ce_count=ce_cnt, pe_count=pe_cnt, total=ce_cnt + pe_cnt,
                higher_high=max(c.high, p.high), lower_low=min(c.low, p.low)))
    return pd.DataFrame(results)


def matches_of(res, min_total):
    if res.empty:
        return res
    return res[res["total"] >= min_total].sort_values(
        ["total", "ce_strike", "pe_strike"], ascending=[False, True, True]).reset_index(drop=True)


# ============================== UI HELPERS ===========================
def show_df(obj, **kw):
    for extra in ({"width": "stretch"}, {"use_container_width": True}, {}):
        try:
            st.dataframe(obj, **extra, **kw)
            return
        except Exception:
            continue
    st.dataframe(obj)                                  # last resort (very old Streamlit)


def show_chart(chart):
    for extra in ({"width": "stretch"}, {"use_container_width": True}, {}):
        try:
            st.altair_chart(chart, **extra)
            return
        except Exception:
            continue


class _FallbackStatus:
    """Used on Streamlit versions that do not have st.status."""
    def __init__(self, label):
        self._ph = st.empty()
        self._ph.info(label)

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def update(self, label=None, state=None, expanded=None):
        if label:
            {"complete": self._ph.success, "error": self._ph.error}.get(state, self._ph.info)(label)


def make_status(label):
    if hasattr(st, "status"):
        return st.status(label, expanded=True)
    return _FallbackStatus(label)


def kpi(label, value, sub="", tone=""):
    return (f'<div class="kpi {tone}"><div class="kpi-l">{label}</div>'
            f'<div class="kpi-v">{value}</div><div class="kpi-s">{sub}</div></div>')


def pair_card(r):
    return (
        '<div class="pair"><div class="pair-top">'
        f'<span class="tag ce">CE {int(r.ce_strike)}</span><span class="tag pe">PE {int(r.pe_strike)}</span>'
        f'<span class="score">{int(r.total)}<small>/8</small></span></div>'
        f'<div class="pair-sub">CE count {int(r.ce_count)} &nbsp;·&nbsp; PE count {int(r.pe_count)}</div>'
        '<div class="pair-grid">'
        f'<div><span>Higher high</span><b>{r.higher_high:,.2f}</b></div>'
        f'<div><span>Lower low</span><b>{r.lower_low:,.2f}</b></div>'
        '</div></div>'
    )


def wide_table(df):
    out = pd.DataFrame({"Strike": sorted(df["strike"].unique())}).set_index("Strike")
    for t in ("CE", "PE"):
        sub = df[df["type"] == t].set_index("strike")
        for v in ("open", "high", "low", "close"):
            out[f"{t} {v.title()}"] = sub[v]
    return out


def heatmap(res, min_total):
    base = alt.Chart(res).encode(
        x=alt.X("pe_strike:O", title="PE strike"),
        y=alt.Y("ce_strike:O", title="CE strike"),
    )
    rect = base.mark_rect().encode(
        color=alt.Color("total:Q", scale=alt.Scale(scheme="blues", domain=[0, 8]), title="Total",
                        legend=alt.Legend(orient="bottom", direction="horizontal", gradientLength=180)),
        tooltip=[alt.Tooltip("ce_strike:O", title="CE strike"), alt.Tooltip("pe_strike:O", title="PE strike"),
                 alt.Tooltip("ce_count:Q", title="CE count"), alt.Tooltip("pe_count:Q", title="PE count"),
                 alt.Tooltip("total:Q", title="Total"),
                 alt.Tooltip("higher_high:Q", title="Higher high", format=",.2f"),
                 alt.Tooltip("lower_low:Q", title="Lower low", format=",.2f")],
    )
    ring = base.mark_rect(fillOpacity=0, strokeWidth=3).encode(
        stroke=alt.condition(alt.datum.total >= min_total, alt.value("#16a34a"), alt.value("transparent")))
    text = base.mark_text(fontWeight="bold", fontSize=14).encode(
        text="total:Q",
        color=alt.condition(alt.datum.total >= 4, alt.value("white"), alt.value("#0f172a")))
    return (rect + ring + text).properties(height=400)


def range_chart(df):
    d = df.dropna(subset=["high", "low"]).copy()
    if d.empty:
        return None
    d["strike"] = d["strike"].astype(int)
    d[["open", "high", "low", "close"]] = d[["open", "high", "low", "close"]].astype(float)
    return alt.Chart(d[["type", "strike", "open", "high", "low", "close"]]).mark_bar(size=14).encode(
        x=alt.X("strike:O", title="Strike"),
        y=alt.Y("low:Q", title="Candle range (₹)", scale=alt.Scale(zero=False)),
        y2="high:Q",
        xOffset="type:N",
        color=alt.Color("type:N", title="Type", legend=alt.Legend(orient="bottom", direction="horizontal"),
                        scale=alt.Scale(domain=["CE", "PE"], range=["#16a34a", "#db2777"])),
        tooltip=["type:N", "strike:O", "open:Q", "high:Q", "low:Q", "close:Q"],
    ).properties(height=320)


# ====================================================================================
# ===================== ADDED: STRATEGY SWITCH + NEW STRATEGIES ======================
# ====================================================================================
# Everything above this line is the original app, unchanged. The original strategy keeps
# running exactly as before when it is selected; the two strategies below reuse its
# credentials, login(), load_master(), fetch_candle(), kpi() and styling.
import math                                  # used by the Realtime Ideal Premium strategy
STRAT_ORIGINAL = "Candle & Pair Analyzer"
STRAT_PIVOT = "195-min Pivot (9:15 & 12:30)"
STRAT_PREMIUM = "Premium Match (High − x%)"
STRAT_IDEAL = "Realtime Ideal Premium"
TWO_INDICES = ["NIFTY", "SENSEX"]          # 9:15 / 12:30 logic applies to NSE/BSE index options


def _opt_chain(index_name, day):
    """Live option contracts of an index with parsed expiry / strike / CE-PE columns."""
    df = load_master()
    cfg = INDICES[index_name]
    df = df[(df["instrumenttype"] == "OPTIDX") & (df["name"] == index_name)
            & (df["exch_seg"] == cfg["opt_exch"])].copy()
    df["expiry_d"] = pd.to_datetime(df["expiry"], format="%d%b%Y", errors="coerce").dt.date
    df = df[df["expiry_d"].notna() & (df["expiry_d"] >= max(day, today_ist()))]
    df["strike_f"] = (df["strike"].astype(float) / 100).round(2)
    df["otype"] = df["symbol"].str[-2:]
    return df


def _hero(title, sub, chip):
    st.markdown(f'<div class="hero"><div><h1>{title}</h1><p>{sub}</p></div>'
                f'<div class="chip">{chip}</div></div>', unsafe_allow_html=True)


def _pick_contract(prefix, need_pct=False, types=("CE", "PE")):
    """Shared sidebar inputs: index, date, expiry, CE/PE, strike. Returns a dict or stops."""
    sb = st.sidebar
    sb.markdown("### ⚙️ Parameters")
    index_name = sb.selectbox("Index", TWO_INDICES, key=f"{prefix}_index",
                              format_func=lambda k: f"{INDICES[k]['label']} · {INDICES[k]['venue']}")
    day = sb.date_input("Date", value=today_ist(), max_value=today_ist(), key=f"{prefix}_day")
    chain = _opt_chain(index_name, day)
    if chain.empty:
        st.error("No live contracts found for this index and date.")
        st.stop()
    expiry = sb.selectbox("Expiry date", sorted(chain["expiry_d"].unique()), key=f"{prefix}_exp",
                          format_func=lambda d: d.strftime("%d %b %Y"))
    otype = sb.radio("Option type", list(types), horizontal=True, key=f"{prefix}_type")
    chain = chain[chain["expiry_d"] == expiry]
    if otype == "Both":                       # only strikes that exist for both CE and PE
        strikes = sorted(set(chain[chain["otype"] == "CE"]["strike_f"]) & set(chain[chain["otype"] == "PE"]["strike_f"]))
    else:
        strikes = sorted(chain[chain["otype"] == otype]["strike_f"].unique())
    if not strikes:
        st.error("No strikes found for this selection.")
        st.stop()
    near = min(range(len(strikes)), key=lambda i: abs(strikes[i] - INDICES[index_name]["default_strike"]))
    strike = sb.selectbox("Strike", strikes, index=near, format_func=lambda x: f"{x:g}",
                          key=f"{prefix}_strike_{index_name}_{expiry}_{otype}")
    return dict(index=index_name, day=day, chain=chain, expiry=expiry, otype=otype, strike=strike)


def _num(v, nd=2):
    return "–" if v is None or pd.isna(v) else f"{v:,.{nd}f}"


# ------------------------------ Strategy: 195-min pivot ------------------------------
PIVOT_CANDLES = {"9:15 AM": ("09:15", "12:30"), "12:30 PM": ("12:30", None)}   # None = session close


def pivot_session_close(day, expiry):
    """Index-option closing time (changed twice in 2026)."""
    if day >= date(2026, 12, 7):
        return "15:30" if day == expiry else "15:45"      # expiring index contract stops at 15:30
    if day >= date(2026, 8, 3):
        return "15:40"
    return "15:30"


def pivot_fetch_day(smart, exch, token, day, close):
    params = dict(exchange=exch, symboltoken=token, interval="FIVE_MINUTE",
                  fromdate=f"{day} 09:15", todate=f"{day} {close}")
    err = "no response"
    for wait in (2, 4, 8):
        try:
            res = smart.getCandleData(params)
            if res and res.get("status"):
                return [(datetime.fromisoformat(r[0]).replace(tzinfo=None), *r[1:]) for r in res.get("data") or []]
            err = (res or {}).get("message", err)
        except Exception as e:
            err = str(e)
        time.sleep(wait)
    raise RuntimeError(f"Candle download failed: {err}")


def pivot_build(bars, day, close, now):
    rows = []
    for name, (start, end) in PIVOT_CANDLES.items():
        t0 = datetime.combine(day, datetime.strptime(start, "%H:%M").time())
        t1 = datetime.combine(day, datetime.strptime(end or close, "%H:%M").time())
        part = sorted(b for b in bars if t0 <= b[0] < t1)
        row = dict(Candle=name, Window=f"{start}–{end or close}", High=None, Low=None, Close=None,
                   Pivot=None, Bars=f"{len(part)}/{int((t1 - t0).total_seconds() // 300)}",
                   Status="Not started" if now < t0 else "No trades")
        if part:
            hi, lo, cl = max(b[2] for b in part), min(b[3] for b in part), part[-1][4]
            row.update(High=hi, Low=lo, Close=cl, Pivot=round((hi + lo + cl) / 3, 2),
                       Status="Provisional" if now < t1 else "Final")
        rows.append(row)
    return pd.DataFrame(rows)


def run_pivot_strategy():
    _hero("195-Minute Pivot", "Pivot = (High + Low + Close) ÷ 3 for the 9:15 AM and 12:30 PM candles",
          "9:15 · 12:30 PIVOTS")
    p = _pick_contract("pv")
    choice = st.sidebar.radio("Pivot to show", ["Both", "9:15 AM", "12:30 PM"], index=0, key="pv_choice")
    run = st.sidebar.button("▶ Calculate pivot", type="primary", key="pv_run")
    sel = (p["index"], p["day"], p["expiry"], p["otype"], p["strike"])

    if run:
        st.session_state.pop("pv_result", None)
        row = p["chain"][(p["chain"]["strike_f"] == p["strike"]) & (p["chain"]["otype"] == p["otype"])].iloc[0]
        close = pivot_session_close(p["day"], p["expiry"])
        try:
            if p["day"].weekday() >= 5:
                st.info("This date is a weekend. Data exists only if the exchange held a special session.")
            with st.spinner(f"Fetching {row['symbol']}…"):
                bars = pivot_fetch_day(login(), INDICES[p["index"]]["opt_exch"], row["token"], p["day"], close)
            if not bars:
                st.warning("No candles returned. Check for a holiday, a date before the contract was listed, "
                           "an untraded strike, or a session that has not started.")
            else:
                st.session_state["pv_result"] = dict(
                    sel=sel, symbol=row["symbol"],
                    table=pivot_build(bars, p["day"], close, datetime.now(IST).replace(tzinfo=None)))
        except Exception as e:
            st.error(f"An error occurred: {e}")

    R = st.session_state.get("pv_result")
    if not R or R["sel"] != sel:                       # never show numbers for other inputs
        st.markdown('<div class="welcome"><h3>Ready when you are</h3><p>Pick the contract in the sidebar, '
                    'then click <b>Calculate pivot</b>.</p></div>', unsafe_allow_html=True)
        return
    table = R["table"] if choice == "Both" else R["table"][R["table"]["Candle"] == choice]
    st.markdown(f'<div class="section-title">{R["symbol"]} · {p["day"]:%d %b %Y} · expiry '
                f'{p["expiry"]:%d %b %Y}</div>', unsafe_allow_html=True)
    for col, (_, r) in zip(st.columns(len(table)), table.iterrows()):
        col.markdown(kpi(f"{r['Candle']} pivot", _num(r["Pivot"]),
                         f"H {_num(r['High'])} · L {_num(r['Low'])} · C {_num(r['Close'])} · "
                         f"{r['Window']} · {r['Status']}", "good" if r["Status"] == "Final" else "warn"),
                     unsafe_allow_html=True)
    st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)
    show_df(table.style.format({c: _num for c in ["High", "Low", "Close", "Pivot"]}), hide_index=True)
    st.caption("Bars = 5-minute candles that traded / expected. A low count means an illiquid strike.")
    st.download_button("⬇ Download pivot (CSV)", table.to_csv(index=False).encode(),
                       file_name=f"pivot_{R['symbol']}_{p['day']}.csv", mime="text/csv")


# ------------------------------ Strategy: premium match ------------------------------
def _pm_one(smart, status, chain, p, ot, candle_start, cfg, pct):
    """Premium-match calculation for ONE option type (ot = 'CE' or 'PE') at the selected strike."""
    row = chain[(chain["strike_f"] == p["strike"]) & (chain["otype"] == ot)].iloc[0]
    status.update(label=f"Fetching {row['symbol']}…")
    base = fetch_candle(smart, cfg["opt_exch"], row["token"], candle_start, cfg["session_open"])
    if not base:
        raise RuntimeError(f"No 9:15 candle for {ot} {p['strike']:g} (no trade, holiday, or rate limit). "
                           "Try again in a minute.")
    s = round(base["high"] * (1 - pct / 100), 2)
    ref_pct = 80.71                       # display-only reference value
    ref_val = round(base["high"] * (1 - ref_pct / 100), 2)
    st.write(f"✅ {row['symbol']} 9:15 high **{base['high']:,.2f}** → s = **{s:,.2f}**")

    opp = "PE" if ot == "CE" else "CE"
    orows = chain[chain["otype"] == opp].drop_duplicates("strike_f").sort_values("strike_f")
    ostrikes = list(orows["strike_f"])
    info = {r.strike_f: (r.token, r.symbol) for r in orows.itertuples()}
    probes = {}

    def probe(i):
        if i not in probes:
            k = ostrikes[i]
            token, symbol = info[k]
            status.update(label=f"Probing {symbol} ({len(probes) + 1})")
            c = fetch_candle(smart, cfg["opt_exch"], token, candle_start, cfg["session_open"])
            probes[i] = dict(strike=int(k), symbol=symbol, open=c["open"] if c else None,
                             high=c["high"] if c else None, low=c["low"] if c else None,
                             close=c["close"] if c else None)
        return probes[i]["close"]

    # Option premiums move one way with strike (PE rises with strike, CE falls), so a binary
    # search finds the crossing point with ~8 calls instead of scanning every strike.
    lo, hi = 0, len(ostrikes) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        prem = probe(mid)
        below = prem is None or prem < s
        if opp == "PE":
            lo, hi = (mid + 1, hi) if below else (lo, mid - 1)
        else:
            lo, hi = (lo, mid - 1) if below else (mid + 1, hi)

    def best_idx():
        ok = [i for i, q in probes.items() if q["close"] is not None]
        return min(ok, key=lambda i: (abs(probes[i]["close"] - s), probes[i]["strike"])) if ok else None

    b = best_idx()
    if b is None:
        raise RuntimeError(f"No traded {opp} candle found near s = {s:,.2f}.")
    for j in range(b - 2, b + 3):             # verify the neighbours of the best hit
        if 0 <= j < len(ostrikes):
            probe(j)
    b = best_idx()
    tbl = pd.DataFrame(probes.values()).dropna(subset=["close"])
    tbl["diff"] = (tbl["close"] - s).round(2)
    tbl["abs_diff"] = tbl["diff"].abs()
    tbl = tbl.sort_values("strike").reset_index(drop=True)
    return dict(otype=ot, label=f"{p['strike']:g} {ot}", base_symbol=row["symbol"], base=base, s=s, opp=opp,
                best=probes[b], table=tbl, expiry=p["expiry"], day=p["day"], pct=pct, calls=len(probes),
                ref_pct=ref_pct, ref_val=ref_val)


def _pm_show(R):
    best, base = R["best"], R["base"]
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.markdown(kpi("Selected contract", R["label"], f"{R['day']:%d %b %Y} · 9:15 candle"), unsafe_allow_html=True)
    c2.markdown(kpi("9:15 high", _num(base["high"]), f"O {_num(base['open'])} · L {_num(base['low'])} · "
                    f"C {_num(base['close'])}"), unsafe_allow_html=True)
    c3.markdown(kpi("Target s", _num(R["s"]), f"High − {R['pct']:.2f}%"), unsafe_allow_html=True)
    c4.markdown(kpi(f"Matched {R['opp']} strike", f"{best['strike']:,}", f"9:15 close {_num(best['close'])} · "
                    f"off by {abs(best['close'] - R['s']):,.2f}", "good"), unsafe_allow_html=True)
    c5.markdown(kpi(f"High − {R['ref_pct']:.2f}%", _num(R["ref_val"]), "reference value only"),
                unsafe_allow_html=True)
    st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)
    st.markdown(
        f'<div class="verdict hit"><div class="big">{best["strike"]:,}</div><div class="txt">'
        f'<b>{R["opp"]} strike nearest to s ({R["s"]:,.2f})</b><br><span>{best["symbol"]} · 9:15 close '
        f'{_num(best["close"])} · expiry {R["expiry"]:%d %b %Y}</span></div></div>', unsafe_allow_html=True)
    st.markdown('<div class="section-title">Strikes checked (9:15 candle)</div>', unsafe_allow_html=True)
    show = R["table"].rename(columns=str.title).rename(columns={"Abs_Diff": "Abs Diff"})
    show_df(show.style.format({c: _num for c in ["Open", "High", "Low", "Close", "Diff", "Abs Diff"]})
            .apply(lambda r: ["background-color: rgba(22,163,74,.15); font-weight: 600"
                              if r["Strike"] == best["strike"] else "" for _ in r], axis=1), hide_index=True)
    st.caption(f"{R['calls']} contracts probed using a binary search on strike. Premiums fall as CE strikes rise "
               "and as PE strikes fall, so the nearest match sits where they cross s.")
    st.download_button("⬇ Download strikes checked (CSV)", R["table"].to_csv(index=False).encode(),
                       file_name=f"premium_match_{R['base_symbol']}_{R['day']}.csv", mime="text/csv",
                       key=f"pm_dl_{R['otype']}")


def run_premium_strategy():
    _hero("Premium Match", "High of the selected strike's 9:15 candle, minus x%, matched to the opposite side",
          "9:15 · 5-MIN · CE ↔ PE")
    p = _pick_contract("pm", types=("CE", "PE", "Both"))
    pct = st.sidebar.number_input("Reduction from high (%)", min_value=0.0, max_value=100.0,
                                  value=77.81, step=0.01, format="%.2f", key="pm_pct")
    run = st.sidebar.button("▶ Find matching strike", type="primary", key="pm_run")
    st.sidebar.markdown('<div class="small-note">s = High × (1 − x%). The opposite side (PE for a CE, CE for a PE) '
                        'is searched for the strike whose 9:15 candle close is nearest to s. '
                        'Choose <b>Both</b> to run the CE and the PE of the selected strike together.</div>',
                        unsafe_allow_html=True)
    sel = (p["index"], p["day"], p["expiry"], p["otype"], p["strike"], pct)
    cfg = INDICES[p["index"]]
    run_types = ["CE", "PE"] if p["otype"] == "Both" else [p["otype"]]

    if run:
        st.session_state.pop("pm_result", None)
        try:
            candle_start = datetime.combine(p["day"], datetime.min.time()).replace(hour=9, minute=15)
            if p["day"] == today_ist() and candle_start + timedelta(minutes=5) > datetime.now(IST).replace(tzinfo=None):
                st.warning("The 9:15 candle has not closed yet, so its values may be partial.")
            items = []
            with make_status("Connecting to Angel One…") as status:
                smart = login()
                st.write("✅ Logged in")
                for ot in run_types:
                    try:
                        items.append(_pm_one(smart, status, p["chain"], p, ot, candle_start, cfg, pct))
                    except Exception as e:                 # one side failing must not hide the other
                        items.append(dict(otype=ot, label=f"{p['strike']:g} {ot}", error=str(e)))
                if all("error" in it for it in items):
                    status.update(label="Finished with errors", state="error")
                else:
                    status.update(label="Done", state="complete", expanded=False)
            st.session_state["pm_result"] = dict(sel=sel, items=items)
        except Exception as e:
            st.error(f"An error occurred: {e}")

    R = st.session_state.get("pm_result")
    if not R or R["sel"] != sel:
        st.markdown('<div class="welcome"><h3>Ready when you are</h3><p>Pick the contract and percentage in the '
                    'sidebar, then click <b>Find matching strike</b>.</p></div>', unsafe_allow_html=True)
        return

    def render(it):
        if "error" in it:
            st.error(f"{it['label']}: {it['error']}")
        else:
            _pm_show(it)

    if len(R["items"]) == 1:
        render(R["items"][0])
    else:
        for tab, it in zip(st.tabs([f"{i['label']}" for i in R["items"]]), R["items"]):
            with tab:
                render(it)


# ------------------------------ Strategy: realtime ideal premium ------------------------------
IP_RATE, IP_DIV = 0.10, 0.01            # same constants as the Option Fair Premium page (r = 10%, q = 1%)


def ip_erf(x):                          # same erf approximation as the HTML page
    sign = 1 if x >= 0 else -1
    x = abs(x)
    a1, a2, a3, a4, a5, p = 0.254829592, -0.284496736, 1.421413741, -1.453152027, 1.061405429, 0.3275911
    t = 1 / (1 + p * x)
    y = 1 - (((((a5 * t + a4) * t) + a3) * t + a2) * t + a1) * t * math.exp(-x * x)
    return sign * y


def ip_norm_cdf(x):
    return (1 + ip_erf(x / math.sqrt(2))) / 2


def ip_black_scholes(S, K, vol, days, r=IP_RATE, q=IP_DIV):
    """Fair CE / PE premium. vol is a fraction (VIX / 100); T = days / 365."""
    T = days / 365
    d1 = (math.log(S / K) + (r - q + 0.5 * vol * vol) * T) / (vol * math.sqrt(T))
    d2 = d1 - vol * math.sqrt(T)
    call = S * math.exp(-q * T) * ip_norm_cdf(d1) - K * math.exp(-r * T) * ip_norm_cdf(d2)
    put = K * math.exp(-r * T) * ip_norm_cdf(-d2) - S * math.exp(-q * T) * ip_norm_cdf(-d1)
    return call, put, d1, d2


def ip_ltp(smart, cfg):
    res = smart.ltpData(cfg["spot_exch"], cfg["spot_symbol"], cfg["spot_token"])
    if not res or not res.get("data") or "ltp" not in res["data"]:
        raise RuntimeError(f"No live price for {cfg['label']}: {(res or {}).get('message', 'no response')}")
    return float(res["data"]["ltp"])


def run_ideal_premium_strategy():
    _hero("Realtime Ideal Premium", "Black-Scholes fair CE / PE premium from live spot and India VIX",
          "LIVE · SPOT + VIX")
    sb = st.sidebar
    sb.markdown("### ⚙️ Parameters")
    index_name = sb.selectbox("Index", TWO_INDICES, key="ip_index",
                              format_func=lambda k: f"{INDICES[k]['label']} · {INDICES[k]['venue']}")
    try:                                           # default to the nearest live expiry
        default_exp = min(_opt_chain(index_name, today_ist())["expiry_d"])
    except Exception:
        default_exp = today_ist() + timedelta(days=7)
    strike = sb.number_input("Strike price", min_value=1.0, value=float(INDICES[index_name]["default_strike"]),
                             step=float(INDICES[index_name]["step"]), format="%.2f", key=f"ip_strike_{index_name}")
    expiry = sb.date_input("Expiry date", value=default_exp, key=f"ip_exp_{index_name}")
    run = sb.button("▶ Get live price & calculate", type="primary", key="ip_run")
    sb.markdown(f'<div class="small-note">Spot and India VIX are fetched live from Angel One each time you click. '
                f'VIX is used as the volatility, r = {IP_RATE:.0%}, q = {IP_DIV:.0%}, T = days to expiry ÷ 365.</div>',
                unsafe_allow_html=True)
    sel = (index_name, strike, expiry)

    if run:
        st.session_state.pop("ip_result", None)
        try:
            days = (expiry - today_ist()).days
            if days <= 0:
                st.error("Invalid expiry: choose a date after today.")
            else:
                with st.spinner("Fetching live spot and India VIX…"):
                    smart = login()
                    spot = ip_ltp(smart, INDICES[index_name])
                    time.sleep(CALL_DELAY)
                    vix = ip_ltp(smart, VIX_CFG)
                if vix <= 0:
                    raise RuntimeError("India VIX returned 0, so the fair premium can't be calculated.")
                call, put, d1, d2 = ip_black_scholes(spot, strike, vix / 100, days)
                st.session_state["ip_result"] = dict(
                    sel=sel, spot=spot, vix=vix, days=days, call=call, put=put,
                    at=datetime.now(IST).strftime("%d %b %Y %H:%M:%S"))
        except Exception as e:
            st.error(f"An error occurred: {e}")

    R = st.session_state.get("ip_result")
    if not R or R["sel"] != sel:
        st.markdown('<div class="welcome"><h3>Ready when you are</h3><p>Enter the strike and expiry in the sidebar, '
                    'then click <b>Get live price &amp; calculate</b>.</p></div>', unsafe_allow_html=True)
        return
    st.markdown(f'<div class="section-title">{INDICES[index_name]["label"]} {strike:g} · expiry '
                f'{expiry:%d %b %Y} · fetched {R["at"]}</div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    c1.markdown(kpi("Spot", _num(R["spot"]), INDICES[index_name]["label"]), unsafe_allow_html=True)
    c2.markdown(kpi("India VIX", _num(R["vix"]), "used as volatility"), unsafe_allow_html=True)
    c3.markdown(kpi("Days to expiry", f"{R['days']}", f"T = {R['days']}/365"), unsafe_allow_html=True)
    st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)
    d1_, d2_ = st.columns(2)
    d1_.markdown(kpi(f"CE ideal premium · {strike:g}", _num(R["call"]), "Black-Scholes", "good"), unsafe_allow_html=True)
    d2_.markdown(kpi(f"PE ideal premium · {strike:g}", _num(R["put"]), "Black-Scholes", "good"), unsafe_allow_html=True)


# ------------------------------ Strategy switch ------------------------------
STRATEGY = st.sidebar.radio("📌 Strategy", [STRAT_ORIGINAL, STRAT_PIVOT, STRAT_PREMIUM, STRAT_IDEAL], key="strategy_choice")
st.sidebar.markdown("---")
if STRATEGY == STRAT_PIVOT:
    run_pivot_strategy()
    st.stop()
elif STRATEGY == STRAT_PREMIUM:
    run_premium_strategy()
    st.stop()
elif STRATEGY == STRAT_IDEAL:
    run_ideal_premium_strategy()
    st.stop()
# STRAT_ORIGINAL falls through to the original app below, untouched.

# =============================== HEADER ==============================
st.markdown(
    """ <div class="hero"> <div> <h1>Option Candle &amp; Pair Analyzer</h1> <p>Angel One SmartAPI &nbsp;·&nbsp; Nifty 50 &nbsp;·&nbsp; Sensex &nbsp;·&nbsp; Crude Oil &nbsp;·&nbsp; Crude Oil Mini</p> </div> <div class="chip">5-MIN CANDLES · CE × PE OVERLAP</div> </div> """,
    unsafe_allow_html=True,
)

# ============================== SIDEBAR ==============================
st.sidebar.markdown("### ⚙️ Parameters")
index_name = st.sidebar.selectbox(
    "Market / Instrument", list(INDICES.keys()),
    format_func=lambda k: f"{INDICES[k]['label']} · {INDICES[k]['venue']}")
cfg = INDICES[index_name]
step = cfg["step"]


def make_times(start, end):
    t, e, out = datetime.strptime(start, "%H:%M"), datetime.strptime(end, "%H:%M"), []
    while t <= e:
        out.append(t.strftime("%H:%M"))
        t += timedelta(minutes=5)
    return out


time_options = make_times(*cfg["hours"])
is_mcx = cfg["opt_exch"] == "MCX"
t_text = st.sidebar.selectbox("Candle start time", options=time_options,
                              index=0 if is_mcx else 1, key=f"time_{index_name}")
_h, _m = map(int, t_text.split(":"))
_end = datetime(2000, 1, 1, _h, _m) + timedelta(minutes=5)
st.sidebar.caption(f"Candle window: {t_text} – {_end.strftime('%H:%M')}")

d_text = st.sidebar.date_input("Date", value=today_ist(), max_value=today_ist())
centre = st.sidebar.number_input(f"Centre strike (multiple of {step})", min_value=0,
                                 value=cfg["default_strike"], step=step, key=f"strike_{index_name}")
expiry_option = st.sidebar.radio("Expiry", ["Current", "Next"], horizontal=True)
if is_mcx:
    st.sidebar.caption("Crude oil options expire monthly: Current = nearest expiry, Next = the one after.")
min_total = st.sidebar.slider("Minimum total for a pair match", min_value=1, max_value=8, value=6)
run_button = st.sidebar.button("▶ Run lookup & analysis", type="primary")
st.sidebar.markdown(
    '<div class="small-note">Strikes covered: centre −3 to +3 (7 strikes × CE/PE = 14 contracts).</div>',
    unsafe_allow_html=True)

# ============================ EXECUTION FLOW =========================
if run_button:
    if centre % step != 0:
        st.error(f"{cfg['label']} strikes move in steps of {step}. Centre strike must be a multiple of {step}.")
    else:
        try:
            candle_start = datetime.combine(d_text, datetime.min.time()).replace(hour=_h, minute=_m)
            if d_text == today_ist() and candle_start + timedelta(minutes=5) > datetime.now(IST).replace(tzinfo=None):
                st.warning("That candle has not closed yet, so its values may be partial.")
            with make_status("Connecting to Angel One…") as status:
                smart = login()
                st.write("✅ Logged in")
                status.update(label="Loading option contracts…")
                expiry, cmap = load_option_map(index_name, expiry_option)
                st.write(f"✅ {cfg['label']} expiry ({expiry_option}): **{expiry}**")

                strikes = [centre + i * step for i in range(-N_AROUND, N_AROUND + 1)]
                rows, total_steps, current_step = [], len(strikes) * 2, 0
                bar = st.progress(0.0)
                for strike in strikes:
                    for otype in ("CE", "PE"):
                        current_step += 1
                        info = cmap.get((strike, otype))
                        if not info:
                            bar.progress(current_step / total_steps)
                            continue
                        token, symbol = info
                        status.update(label=f"Fetching {symbol} ({current_step}/{total_steps})")
                        c = fetch_candle(smart, cfg["opt_exch"], token, candle_start, cfg["session_open"])
                        rows.append(dict(
                            candle_time=candle_start.strftime("%Y-%m-%d %H:%M"),
                            index=index_name, expiry=str(expiry), strike=int(strike), type=otype,
                            symbol=symbol,
                            open=c["open"] if c else None, high=c["high"] if c else None,
                            low=c["low"] if c else None, close=c["close"] if c else None,
                            volume=c["volume"] if c else None))
                        bar.progress(current_step / total_steps)

                df = pd.DataFrame(rows)
                if df.empty:
                    status.update(label="No contracts found for those inputs", state="error")
                    st.session_state.pop("result", None)
                    st.warning("No contracts were found for that strike / expiry. Check the strike level.")
                else:
                    df = df.sort_values(["strike", "type"]).reset_index(drop=True)
                    res = compute_pairs(df)
                    st.session_state["result"] = dict(
                        df=df, res=res, label=cfg["label"], index=index_name, expiry=expiry,
                        pick=expiry_option, day=d_text, start=t_text, end=_end.strftime("%H:%M"),
                        centre=int(centre), step=step)
                    status.update(label="Done", state="complete", expanded=False)
        except Exception as e:
            st.error(f"An error occurred: {e}")

# ============================== RESULTS ==============================
R = st.session_state.get("result")
tab_match, tab_data, tab_matrix, tab_track = st.tabs(
    ["🎯 Matches", "📋 Candle data", "🧮 Pair matrix", "📡 Index tracker"])

if not R:
    for tab in (tab_match, tab_data, tab_matrix):
        with tab:
            st.markdown(
                '<div class="welcome"><h3>Ready when you are</h3>'
                '<p>Pick a market, candle time and centre strike in the sidebar, then click '
                '<b>Run lookup &amp; analysis</b>.</p>'
                '<p class="only-mobile">On a phone, tap the <b>»</b> arrow at the top-left to open the sidebar.</p></div>', unsafe_allow_html=True)
else:
    df, res = R["df"], R["res"]
    matched = matches_of(res, min_total)
    got = int(df["open"].notna().sum())
    best = int(res["total"].max()) if not res.empty else 0

    with tab_match:
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.markdown(kpi("Market", R["label"], f"Expiry {R['expiry']} ({R['pick']})"), unsafe_allow_html=True)
        c2.markdown(kpi("Candle", f"{R['start']}–{R['end']}", R["day"].strftime("%d %b %Y")), unsafe_allow_html=True)
        c3.markdown(kpi("Centre strike", f"{R['centre']:,}", f"−3 … +3 · step {R['step']}"), unsafe_allow_html=True)
        c4.markdown(kpi("Candles received", f"{got}/{len(df)}", "CE + PE contracts"), unsafe_allow_html=True)
        c5.markdown(kpi("Matched pairs", f"{len(matched)}", f"threshold ≥ {min_total} · best {best}/8",
                        "good" if len(matched) else "warn"), unsafe_allow_html=True)

        st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)
        if res.empty:
            st.warning("No complete CE/PE candle data to compare. Some contracts returned no candle "
                       "(no trade, or Angel rate-limited the request). Try again in a minute.")
        elif matched.empty:
            st.markdown(
                f'<div class="verdict miss"><div class="big">{best}</div><div class="txt">'
                f'<b>No pair reached {min_total}</b><br><span>Best total found: {best} of 8 across '
                f'{len(res)} CE × PE pairs. Try lowering the threshold in the sidebar.</span></div></div>',
                unsafe_allow_html=True)
        else:
            st.markdown(
                f'<div class="verdict hit"><div class="big">{len(matched)}</div><div class="txt">'
                f'<b>pair{"s" if len(matched) != 1 else ""} reached a total of {min_total} or more</b><br>'
                f'<span>Highest total {best}/8 · {len(res)} CE × PE pairs compared</span></div></div>',
                unsafe_allow_html=True)
            st.markdown('<div class="section-title">Top matching pairs</div>', unsafe_allow_html=True)
            st.markdown('<div class="pairs">' + "".join(pair_card(r) for r in matched.head(12).itertuples())
                        + "</div>", unsafe_allow_html=True)
            if len(matched) > 12:
                st.caption(f"Showing 12 of {len(matched)} pairs. See the Pair matrix tab for the full list.")

    with tab_data:
        st.markdown('<div class="section-title">OHLC by strike · CE and PE side by side</div>',
                    unsafe_allow_html=True)
        wide = wide_table(df)

        def hl(row):
            on = row.name == R["centre"]
            return ["background-color: rgba(30,58,138,.12); font-weight: 600" if on else "" for _ in row]

        show_df(wide.style.format("{:,.2f}", na_rep="–").apply(hl, axis=1))
        st.caption("Highlighted row = centre strike. “–” means no candle was returned for that contract.")

        st.markdown('<div class="section-title">Candle range by strike</div>', unsafe_allow_html=True)
        try:
            _rc = range_chart(df)
            if _rc is None:
                st.info("No candles were returned, so there is nothing to chart.")
            else:
                show_chart(_rc)
        except Exception:
            st.info("The range chart could not be drawn (older Altair?). The table above has the same numbers.")

        with st.expander("Raw rows (symbols, volume)"):
            show_df(df, hide_index=True)
        st.download_button("⬇ Download candle data (CSV)", df.to_csv(index=False).encode(),
                           file_name=f"candles_{R['index']}_{R['day']}_{R['start'].replace(':', '')}.csv",
                           mime="text/csv")

    with tab_matrix:
        if res.empty:
            st.warning("No complete CE/PE candle data to compare.")
        else:
            st.markdown('<div class="section-title">Total count per CE × PE pair</div>', unsafe_allow_html=True)
            show_chart(heatmap(res, min_total))
            st.caption("Rows = CE strike, columns = PE strike. Each cell = CE count + PE count (max 8). "
                       "Green outline = reached your threshold.")
            st.markdown('<div class="section-title">All pairs</div>', unsafe_allow_html=True)
            full = res.sort_values(["total", "ce_strike", "pe_strike"], ascending=[False, True, True]).rename(columns={
                "ce_strike": "CE strike", "pe_strike": "PE strike", "ce_count": "CE count",
                "pe_count": "PE count", "total": "Total", "higher_high": "Higher high", "lower_low": "Lower low"})
            show_df(full, hide_index=True)
            st.download_button("⬇ Download all pairs (CSV)", full.to_csv(index=False).encode(),
                               file_name=f"pairs_{R['index']}_{R['day']}_{R['start'].replace(':', '')}.csv",
                               mime="text/csv")

# ============================ INDEX TRACKER ==========================
# The tracker refreshes on its own so clicking its button does not jump back to the first tab.
_fragment = getattr(st, "fragment", None) or getattr(st, "experimental_fragment", None) or (lambda f: f)


@_fragment
def _tracker_panel():
    st.markdown('<div class="section-title">Spot index · CMP and 9:15 open (selected date)</div>',
                unsafe_allow_html=True)
    st.caption("Shows Nifty 50, Sensex and India VIX: current value and the day's 9:15 open. Crude oil options trade on futures, so they have no spot index.")
    if st.button("🔄 Get latest CMP & 9:15 open"):
        try:
            with st.spinner("Fetching index data…"):
                smart_temp = SmartConnect(api_key=API_KEY)
                res_temp = smart_temp.generateSession(CLIENT_CODE, PIN, pyotp.TOTP(TOTP_SECRET).now())
                if res_temp and res_temp.get("status"):
                    selected_date_str = d_text.strftime("%Y-%m-%d")
                    out = {}
                    for idx_key, idx_cfg in TRACKER_META.items():          # CHANGED: INDICES -> TRACKER_META
                        if "spot_token" not in idx_cfg:
                            continue
                        try:
                            time.sleep(CALL_DELAY)                              # ADDED: avoid Angel rate limit
                            ltp_res = smart_temp.ltpData(idx_cfg["spot_exch"], idx_cfg["spot_symbol"],
                                                         idx_cfg["spot_token"])
                            cmp_val = ltp_res["data"]["ltp"] if ltp_res and "data" in ltp_res else "N/A"
                            candle_params = {
                                "exchange": idx_cfg["spot_exch"],
                                "symboltoken": idx_cfg["spot_token"],
                                "interval": "ONE_MINUTE",
                                "fromdate": f"{selected_date_str} 09:15",
                                "todate": f"{selected_date_str} 09:16",
                            }
                            candle_res = smart_temp.getCandleData(candle_params)
                            open_val = "N/A"
                            if candle_res and "data" in candle_res and candle_res["data"]:
                                open_val = candle_res["data"][0][1]        # index 1 is open price
                            out[idx_key] = (cmp_val, open_val, selected_date_str)
                        except Exception as e_inner:
                            out[idx_key] = ("error", str(e_inner), selected_date_str)
                    st.session_state["tracker"] = out
                else:
                    st.error("Failed to login to Angel One API.")
        except Exception as e:
            st.error(f"An error occurred: {e}")

    T = st.session_state.get("tracker")
    if T:
        cols = st.columns(len(T))
        for col, (k, (cmp_val, open_val, dstr)) in zip(cols, T.items()):
            if cmp_val == "error":
                col.error(f"{TRACKER_META[k]['label']}: {open_val}")
                continue
            chg = ""
            try:
                chg = f"{float(cmp_val) - float(open_val):+,.2f} vs open"
            except Exception:
                pass
            col.markdown(kpi(TRACKER_META[k]["label"], f"{cmp_val}", f"9:15 open ({dstr}): {open_val} · {chg}"),
                         unsafe_allow_html=True)

with tab_track:
    _tracker_panel()

st.markdown("<div class='small-note' style='margin-top:30px;text-align:center'>"
            "Data from Angel One SmartAPI · For analysis only, not investment advice.</div>",
            unsafe_allow_html=True)