"""Call/Put Vega change tracker (Angel One SmartAPI).  Run: streamlit run vega_app.py"""
import json
import math
import time
from datetime import datetime, timedelta, timezone

import pandas as pd
import pyotp
import requests
import streamlit as st
import streamlit.components.v1 as components
from SmartApi import SmartConnect

st.set_page_config(page_title="Vega Curve", page_icon="📈", layout="wide")

IST = timezone(timedelta(hours=5, minutes=30))
SCRIP_URL = "https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.json"
# name: (option exchange, spot exchange, spot token)
INDICES = {
    "NIFTY": ("NFO", "NSE", "99926000"),
    "BANKNIFTY": ("NFO", "NSE", "99926009"),
    "SENSEX": ("BFO", "BSE", "99919000"),
    "FINNIFTY": ("NFO", "NSE", "99926037"),
    "MIDCPNIFTY": ("NFO", "NSE", "99926074"),
}
RATE = 0.065              # risk-free rate
DELTA_LO, DELTA_HI = 0.05, 0.60
CALL_DELAY = 0.45         # seconds between candle calls (raise if rate-limited)


# ------------------------------- data -------------------------------
@st.cache_resource(ttl=6 * 3600, show_spinner=False)
def login():
    s = st.secrets["angel"]
    smart = SmartConnect(api_key=s["API_KEY"])
    res = smart.generateSession(s["CLIENT_CODE"], s["PIN"], pyotp.TOTP(s["TOTP_SECRET"]).now())
    if not res or not res.get("status"):
        raise RuntimeError(f"Login failed: {res}")
    return smart


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def load_master():
    df = pd.DataFrame(requests.get(SCRIP_URL, timeout=120).json())
    df = df[df["name"].isin(list(INDICES)) & (df["instrumenttype"] == "OPTIDX")].copy()
    df["expiry_d"] = pd.to_datetime(df["expiry"], format="%d%b%Y", errors="coerce").dt.date
    df["strike_f"] = df["strike"].astype(float) / 100
    df["otype"] = df["symbol"].str[-2:]
    return df[["token", "name", "exch_seg", "expiry_d", "strike_f", "otype"]]


def candles(smart, exch, token, day):
    """1-minute closes for one instrument as a Series indexed by naive IST time."""
    params = dict(exchange=exch, symboltoken=token, interval="ONE_MINUTE",
                  fromdate=f"{day} 09:15", todate=f"{day} 15:29")
    error = "no response"
    for wait in (1, 2, 4):
        try:
            res = smart.getCandleData(params)
            time.sleep(CALL_DELAY)
            if res and res.get("status"):
                rows = res.get("data") or []
                return pd.Series({datetime.fromisoformat(r[0]).replace(tzinfo=None): r[4]
                                  for r in rows}, dtype=float)
            error = res
        except Exception as e:
            error = e
        time.sleep(wait)
    raise RuntimeError(f"Candle fetch failed for token {token}: {error}")


# ------------------------------- maths ------------------------------
def cdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def greeks(price, F, K, T, is_call):
    """Black-76: returns (|delta|, vega per 1% IV), or None if IV can't be solved."""
    disc = math.exp(-RATE * T)
    lo, hi = 0.01, 3.0
    for _ in range(40):                                   # bisection on IV
        v = (lo + hi) / 2
        sq = v * math.sqrt(T)
        d1 = math.log(F / K) / sq + sq / 2
        call = disc * (F * cdf(d1) - K * cdf(d1 - sq))
        model = call if is_call else call - disc * (F - K)
        lo, hi = (v, hi) if model < price else (lo, v)
    if v < 0.011 or v > 2.99:
        return None
    delta = disc * (cdf(d1) if is_call else cdf(-d1))
    vega = disc * F * math.exp(-d1 * d1 / 2) / math.sqrt(2 * math.pi) * math.sqrt(T) / 100
    return delta, vega


@st.cache_data(ttl=55, show_spinner="Fetching option candles (about 30-60 s)…")
def build(index, expiry, day, dynamic):
    opt_exch, spot_exch, spot_token = INDICES[index]
    smart = login()
    spot = candles(smart, spot_exch, spot_token, day)
    if spot.empty:
        return pd.DataFrame()

    m = load_master()
    m = m[(m["name"] == index) & (m["exch_seg"] == opt_exch) & (m["expiry_d"] == expiry)]
    strikes = sorted(m["strike_f"].unique())
    atm = min(range(len(strikes)), key=lambda i: abs(strikes[i] - spot.iloc[0]))
    step = strikes[min(atm + 1, len(strikes) - 1)] - strikes[atm] or 50
    years = max((expiry - day).days + 0.25, 0.25) / 365
    width = min(40, max(8, math.ceil(1.8 * 0.15 * math.sqrt(years) * spot.iloc[0] / step) + 2))
    wanted = {"CE": strikes[max(atm - 4, 0):atm + width + 1],
              "PE": strikes[max(atm - width, 0):atm + 5]}

    prices = {}
    for r in m.itertuples():
        if r.strike_f in wanted.get(r.otype, []):
            s = candles(smart, opt_exch, r.token, day)
            if not s.empty:
                prices[(r.strike_f, r.otype)] = s.reindex(spot.index).ffill()

    end = datetime.combine(expiry, datetime.min.time()).replace(hour=15, minute=30)
    both = [k for k, t in prices if t == "CE" and (k, "PE") in prices]
    basket, rows = None, []
    for ts in spot.index:
        T = max((end - ts).total_seconds(), 60) / (365 * 86400)
        px = {key: s[ts] for key, s in prices.items() if pd.notna(s[ts])}
        # forward from put-call parity on the 5 strikes nearest spot
        near = sorted((k for k in both if (k, "CE") in px and (k, "PE") in px),
                      key=lambda k: abs(k - spot[ts]))[:5]
        if not near:
            continue
        F = float(pd.Series([k + (px[k, "CE"] - px[k, "PE"]) * math.exp(RATE * T)
                             for k in near]).median())
        g = {key: greeks(p, F, key[0], T, key[1] == "CE") for key, p in px.items()}
        inside = {k for k, v in g.items() if v and DELTA_LO <= v[0] <= DELTA_HI}
        if basket is None:
            basket = inside                               # strikes locked at the open
        use = inside if dynamic else basket
        row = {"time": ts, "spot": spot[ts]}
        for side, label in (("CE", "call_abs"), ("PE", "put_abs")):
            vals = [g[k][1] for k in use if k[1] == side and g.get(k)]
            row[label] = sum(vals) if vals else None
        rows.append(row)

    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows).set_index("time").ffill().dropna()
    if df.empty:
        return df
    df["call"] = df["call_abs"] - df["call_abs"].iloc[0]
    df["put"] = df["put_abs"] - df["put_abs"].iloc[0]
    df["diff"] = df["put"] - df["call"]
    return df


def signal(diff):
    return "BEARISH" if diff > 0 else "BULLISH" if diff < 0 else "NEUTRAL"


# -------------------------------- UI --------------------------------
def card(col, title, color, value, note, value_color):
    col.markdown(
        f"<div style='border:1px solid #8884;border-radius:10px;overflow:hidden;margin-bottom:8px'>"
        f"<div style='background:{color};color:#fff;padding:6px 12px;font-weight:700'>{title}</div>"
        f"<div style='padding:8px 12px'><div style='font:700 1.6rem monospace;color:{value_color}'>"
        f"{value}</div><small style='opacity:.65'>{note}</small></div></div>",
        unsafe_allow_html=True)


def chart(df, show_spot, name):
    def series(col):
        return json.dumps([{"time": int(t.replace(tzinfo=timezone.utc).timestamp()),
                            "value": round(float(v), 2)} for t, v in df[col].items()])
    spot_js = (f"add('{name}','#2563eb',{series('spot')},{{priceScaleId:'left'}});"
               if show_spot else "")
    components.html(f"""
<div id="c" style="height:430px;background:#fff"></div>
<script src="https://cdn.jsdelivr.net/npm/lightweight-charts@4.2.0/dist/lightweight-charts.standalone.production.js"></script>
<script>
const chart = LightweightCharts.createChart(document.getElementById('c'), {{
  autoSize: true,
  layout: {{background: {{color: '#fff'}}, textColor: '#475569'}},
  grid: {{vertLines: {{color: '#eef2f7'}}, horzLines: {{color: '#eef2f7'}}}},
  leftPriceScale: {{visible: {str(show_spot).lower()}}},
  timeScale: {{timeVisible: true, secondsVisible: false}}
}});
function add(title, color, data, extra) {{
  const s = chart.addLineSeries(Object.assign(
    {{title: title, color: color, lineWidth: 2, lineType: 2}}, extra || {{}}));
  s.setData(data); return s;
}}
const call = add('Call Vega', '#047857', {series('call')});
add('Put Vega', '#b91c1c', {series('put')});
call.createPriceLine({{price: 0, color: '#111827', lineWidth: 2, lineStyle: 0, title: ''}});
{spot_js}
chart.timeScale().fitContent();
</script>""", height=440)


c1, c2, c3, c4 = st.columns([2, 2, 2, 1])
index = c1.selectbox("Index", list(INDICES))
today = datetime.now(IST).date()
master = load_master()
expiries = sorted(e for e in master[master["name"] == index]["expiry_d"].dropna().unique()
                  if e >= today)
if not expiries:
    st.error("No running expiry found.")
    st.stop()
expiry = c2.selectbox("Expiry", expiries, format_func=lambda d: d.strftime("%d-%m-%Y"))
day = c3.date_input("Trading day", today, max_value=today)
minutes = c4.selectbox("Interval (min)", [1, 3, 5, 10, 15, 30, 60])
o1, o2, o3 = st.columns(3)
show_spot = o1.checkbox(f"Show {index}")
auto = o2.checkbox("Auto refresh (60 s)", value=True)
dynamic = o3.checkbox("Re-pick Δ strikes every minute", value=False)


@st.fragment(run_every=60 if auto and day == today else None)
def dashboard():
    try:
        base = build(index, expiry, day, dynamic)
    except Exception as e:
        st.error(str(e))
        return
    if base.empty:
        st.info("No data yet. Pick a trading day, or wait until after 09:15.")
        return
    df = base.resample(f"{minutes}min", origin=base.index[0]).last().dropna()
    last = df.iloc[-1]
    sig = signal(last["diff"])
    tone = lambda v: "#047857" if v >= 0 else "#b91c1c"

    a, b = st.columns(2)
    card(a, "CALL VEGA", "#047857", f"{last['call']:+.2f}",
         f"Open {base['call_abs'].iloc[0]:.2f}", tone(last["call"]))
    card(b, "PUT VEGA", "#dc2626", f"{last['put']:+.2f}",
         f"Open {base['put_abs'].iloc[0]:.2f}", tone(last["put"]))
    a, b = st.columns(2)
    card(a, "DIFFERENCE", "#1f2937", f"{last['diff']:+.2f}",
         f"As of {base.index[-1]:%H:%M} IST", tone(last["diff"]))
    card(b, "SIGNAL", "#0e7490", sig, f"{len(df)} records",
         {"BEARISH": "#b91c1c", "BULLISH": "#047857"}.get(sig, "#64748b"))

    st.subheader("Vega curve")
    chart(df, show_spot, index)

    st.subheader("Time-wise records")
    table = df[["call", "put", "diff"]].iloc[::-1].round(2)
    table["signal"] = table["diff"].map(signal)
    table.index = table.index.strftime("%H:%M")
    table.index.name = "time"
    st.dataframe(table, use_container_width=True, height=330)
    st.download_button("Download CSV", table.to_csv(), f"vega_{index}_{day}.csv", "text/csv")


dashboard()
