import time
from datetime import date, datetime, timedelta, timezone

import pandas as pd
import pyotp
import requests
import streamlit as st
from SmartApi import SmartConnect

st.set_page_config(page_title="Option 195-Min Pivot", page_icon="📐", layout="wide")

IST = timezone(timedelta(hours=5, minutes=30))
SCRIP_URL = "https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.json"
INDICES = {
    "NIFTY": dict(label="Nifty 50", exch="NFO", default_strike=25000),
    "SENSEX": dict(label="Sensex", exch="BFO", default_strike=82000),
}
CANDLES = {"9:15 AM": ("09:15", "12:30"), "12:30 PM": ("12:30", None)}  # None = session close


def now_ist():
    return datetime.now(IST).replace(tzinfo=None)


def at(day, hhmm):
    return datetime.combine(day, datetime.strptime(hhmm, "%H:%M").time())


def session_close(day, expiry):
    """Index option closing time, which changed twice in 2026."""
    if day >= date(2026, 12, 7):
        return "15:30" if day == expiry else "15:45"
    if day >= date(2026, 8, 3):
        return "15:40"
    return "15:30"


# ------------------------------ Data ------------------------------
@st.cache_data(ttl=6 * 3600, show_spinner="Loading option contracts…")
def load_master():
    r = requests.get(SCRIP_URL, timeout=120)
    r.raise_for_status()
    df = pd.DataFrame(r.json())
    df = df[df["name"].isin(list(INDICES)) & (df["instrumenttype"] == "OPTIDX")
            & df["exch_seg"].isin(["NFO", "BFO"])].copy()
    df["expiry_d"] = pd.to_datetime(df["expiry"], format="%d%b%Y", errors="coerce").dt.date
    df["strike_f"] = (df["strike"].astype(float) / 100).round(2)
    df["otype"] = df["symbol"].str[-2:]
    return df.dropna(subset=["expiry_d"])[["token", "symbol", "name", "expiry_d", "strike_f", "otype"]]


def login():
    try:
        s = st.secrets["angel"]
        smart = SmartConnect(api_key=s["API_KEY"])
        res = smart.generateSession(s["CLIENT_CODE"], s["PIN"], pyotp.TOTP(s["TOTP_SECRET"]).now())
    except KeyError as e:
        raise RuntimeError(f"Missing {e} in .streamlit/secrets.toml under [angel].")
    if not res or not res.get("status"):
        raise RuntimeError(f"Login failed: {(res or {}).get('message', 'no response')}")
    return smart


def fetch_day(smart, exch, token, day, close):
    """All 5-minute candles for one contract on one day."""
    params = dict(exchange=exch, symboltoken=token, interval="FIVE_MINUTE",
                  fromdate=f"{day} 09:15", todate=f"{day} {close}")
    error = "no response"
    for wait in (2, 4, 8):  # back off on rate limits
        try:
            res = smart.getCandleData(params)
            if res and res.get("status"):
                return [(datetime.fromisoformat(r[0]).replace(tzinfo=None), *r[1:])
                        for r in res.get("data") or []]
            error = (res or {}).get("message", error)
        except Exception as e:
            error = str(e)
        time.sleep(wait)
    raise RuntimeError(f"Candle download failed: {error}")


# --------------------------- Calculation --------------------------
def build_pivots(bars, day, close, now):
    """Aggregate 5-minute bars into the two candles and compute (H+L+C)/3."""
    rows = []
    for name, (start, end) in CANDLES.items():
        t0, t1 = at(day, start), at(day, end or close)
        part = sorted(b for b in bars if t0 <= b[0] < t1)
        row = dict(Candle=name, Window=f"{start}–{end or close}", High=None, Low=None,
                   Close=None, Pivot=None, Bars=f"{len(part)}/{int((t1 - t0).total_seconds() // 300)}",
                   Status="Not started" if now < t0 else "No trades")
        if part:
            high = max(b[2] for b in part)
            low = min(b[3] for b in part)
            last = part[-1][4]
            row.update(High=high, Low=low, Close=last, Pivot=round((high + low + last) / 3, 2),
                       Status="Provisional" if now < t1 else "Final")
        rows.append(row)
    return pd.DataFrame(rows)


# ------------------------------- UI -------------------------------
st.title("📐 Option 195-Minute Pivot")
st.caption("Pivot = (High + Low + Close) ÷ 3, for the 9:15 AM and 12:30 PM candles")

try:
    master = load_master()
except Exception as e:
    st.error(f"Could not load the contract list: {e}")
    st.stop()

sb = st.sidebar
sb.header("Parameters")
index = sb.selectbox("Index", list(INDICES), format_func=lambda k: INDICES[k]["label"])
day = sb.date_input("Pivot date", value=now_ist().date(), max_value=now_ist().date())
chain = master[(master["name"] == index) & (master["expiry_d"] >= max(day, now_ist().date()))]
if chain.empty:
    st.error("No live contracts found for this index.")
    st.stop()
expiry = sb.selectbox("Expiry date", sorted(chain["expiry_d"].unique()),
                      format_func=lambda d: d.strftime("%d %b %Y"))
otype = sb.radio("Option type", ["CE", "PE"], horizontal=True)
chain = chain[(chain["expiry_d"] == expiry) & (chain["otype"] == otype)]
strikes = sorted(chain["strike_f"].unique())
if not strikes:
    st.error("No strikes found for this selection.")
    st.stop()
nearest = min(range(len(strikes)), key=lambda i: abs(strikes[i] - INDICES[index]["default_strike"]))
strike = sb.selectbox("Strike", strikes, index=nearest, format_func=lambda x: f"{x:g}",
                      key=f"strike_{index}_{expiry}_{otype}")
choice = sb.radio("Pivot to show", ["Both", "9:15 AM", "12:30 PM"], index=0)
run = sb.button("Calculate pivot", type="primary")

selection = (index, day, expiry, otype, strike)

if run:
    st.session_state.pop("result", None)
    contract = chain[chain["strike_f"] == strike].iloc[0]
    close = session_close(day, expiry)
    try:
        if day.weekday() >= 5:
            st.info("This date is a weekend. Data exists only if the exchange held a special session.")
        with st.spinner(f"Fetching {contract['symbol']}…"):
            bars = fetch_day(login(), INDICES[index]["exch"], contract["token"], day, close)
        if not bars:
            st.warning("No candles returned. Check for a holiday, a date before the contract "
                       "was listed, an untraded strike, or a session that has not started.")
        else:
            st.session_state["result"] = dict(
                selection=selection, symbol=contract["symbol"],
                table=build_pivots(bars, day, close, now_ist()))
    except Exception as e:
        st.error(str(e))

result = st.session_state.get("result")
if not result or result["selection"] != selection:  # never show stale numbers
    st.info("Choose your inputs in the sidebar, then select **Calculate pivot**.")
    st.stop()

table = result["table"]
if choice != "Both":
    table = table[table["Candle"] == choice]

st.subheader(result["symbol"])
st.caption(f"{day:%d %b %Y} · Expiry {expiry:%d %b %Y}")

fmt = lambda v: "–" if pd.isna(v) else f"{v:,.2f}"
for col, (_, r) in zip(st.columns(len(table)), table.iterrows()):
    with col.container(border=True):
        st.metric(f"{r['Candle']} pivot", fmt(r["Pivot"]))
        st.write(f"**High** {fmt(r['High'])}  |  **Low** {fmt(r['Low'])}  |  **Close** {fmt(r['Close'])}")
        st.caption(f"{r['Window']} · {r['Status']}")

st.dataframe(table.style.format({c: fmt for c in ["High", "Low", "Close", "Pivot"]}),
             hide_index=True, width="stretch")
st.download_button("Download CSV", table.to_csv(index=False).encode(),
                   file_name=f"pivot_{result['symbol']}_{day}.csv", mime="text/csv")
