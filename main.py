from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from apscheduler.schedulers.background import BackgroundScheduler
import requests, os
import yfinance as yf
from datetime import datetime, time

app = FastAPI(title="NEXUS AI Glitch Trader")

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

# All symbols
NIFTY50_STOCKS = ["RELIANCE.NS", "HDFCBANK.NS", "ICICIBANK.NS", "INFY.NS", "HINDUNILVR.NS", "ITC.NS", "SBIN.NS", "BHARTIARTL.NS", "KOTAKBANK.NS", "LT.NS", "ULTRACEMCO.NS", "BAJFINANCE.NS", "AXISBANK.NS", "SUNPHARMA.NS", "M&M.NS", "HCLTECH.NS", "MARUTI.NS", "TCS.NS", "ONGC.NS", "NTPC.NS", "POWERGRID.NS", "TITAN.NS", "WIPRO.NS", "ASIANPAINT.NS", "ADANIENT.NS", "ADANIPORTS.NS", "APOLLOHOSP.NS", "BAJAJ-AUTO.NS", "BPCL.NS", "BRITANNIA.NS", "CIPLA.NS", "COALINDIA.NS", "DIVISLAB.NS", "DRREDDY.NS", "EICHERMOT.NS", "GRASIM.NS", "HDFCLIFE.NS", "HEROMOTOCO.NS", "HINDALCO.NS", "ICICIPRULI.NS", "IOC.NS", "JSWSTEEL.NS", "LTIM.NS", "SBILIFE.NS", "SHRIRAMFIN.NS", "TATACONSUM.NS", "TATAMOTORS.NS", "TATASTEEL.NS", "TECHM.NS", "TRENT.NS"]
INDICES = ["^NSEI", "^NSEBANK", "^BSESN"]
ALL_SYMBOLS = NIFTY50_STOCKS + INDICES

def get_live_signals():
    try:
        data = yf.download(ALL_SYMBOLS, period="5d", group_by="ticker", auto_adjust=True)
        signals = []
        for symbol in ALL_SYMBOLS:
            try:
                df = data[symbol].dropna()
                if len(df) < 2: continue
                last_close = df['Close'].iloc[-1]
                prev_close = df['Close'].iloc[-2]
                daily_change = (last_close - prev_close) / prev_close * 100
                avg_vol = df['Volume'].rolling(5).mean().iloc[-1]
                rel_vol = df['Volume'].iloc[-1] / avg_vol if avg_vol > 0 else 1.0
                daily_range = (df['High'].iloc[-1] - df['Low'].iloc[-1]) / prev_close * 100

                base_score = abs(daily_change) * 4 + (rel_vol - 1) * 25 + daily_range * 3
                glitch_score = min(98, max(10, int(base_score)))

                if glitch_score > 65:
                    anomaly_type = "Volatility Expansion" if daily_range > 2.5 else "Gap & Reversal" if abs(daily_change) > 1.8 else "Volume Divergence" if rel_vol > 2.2 else "Accumulation Glitch"
                    severity = "HIGH" if glitch_score > 82 else "MEDIUM"
                    action = "BUY" if daily_change > 0 else "SELL"
                    size = f"{min(88, int(glitch_score * 0.82))}%"
                    edge = f"{daily_change:+.2f}%"
                else:
                    anomaly_type = "Normal"
                    severity = "LOW"
                    action = "HOLD"
                    size = "0%"
                    edge = f"{daily_change:+.2f}%"

                signals.append({
                    "symbol": symbol,
                    "category": "Index" if symbol.startswith("^") else "Stock",
                    "type": anomaly_type,
                    "severity": severity,
                    "action": action,
                    "size": size,
                    "edge": edge,
                    "close": round(last_close, 2),
                    "glitch_score": glitch_score,
                    "daily_change_pct": round(daily_change, 2)
                })
            except:
                pass
        signals.sort(key=lambda x: x["glitch_score"], reverse=True)
        return signals
    except:
        return [{"symbol": "SYSTEM", "category": "Error", "type": "Data Issue", "severity": "LOW", "action": "RETRY", "size": "0%", "edge": "0.0%", "close": 0, "glitch_score": 0}]

# Beautiful HTML Dashboard (Step 1)
@app.get("/", response_class=HTMLResponse)
@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard():
    signals = get_live_signals()
    html = """
    <html>
    <head><title>NEXUS AI Glitch Trader</title>
    <style>body{font-family:Arial;background:#0f172a;color:#e2e8f0;padding:20px;}
    table{border-collapse:collapse;width:100%;margin-top:20px;}
    th,td{border:1px solid #334155;padding:10px;text-align:left;}
    th{background:#1e2937;}
    .HIGH{background:#7f1d1d;color:white;}
    .MEDIUM{background:#78350f;color:white;}
    .LOW{background:#14532d;color:white;}
    </style></head>
    <body>
    <h1>🚀 NEXUS AI Glitch Trader — Live</h1>
    <p>Updated: """ + datetime.now().strftime("%Y-%m-%d %H:%M IST") + """</p>
    <table>
    <tr><th>Symbol</th><th>Category</th><th>Type</th><th>Severity</th><th>Action</th><th>Size</th><th>Edge</th><th>Close</th><th>Score</th></tr>
    """
    for s in signals:
        html += f"<tr><td>{s['symbol']}</td><td>{s['category']}</td><td>{s['type']}</td><td class='{s['severity']}'>{s['severity']}</td><td>{s['action']}</td><td>{s['size']}</td><td>{s['edge']}</td><td>{s['close']}</td><td>{s['glitch_score']}</td></tr>"
    html += "</table></body></html>"
    return html

# JSON API (keeps old /signals)
@app.get("/signals")
def get_signals():
    return {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M IST"),
        "signals": get_live_signals(),
        "message": "✅ Real Data + Beautiful Dashboard at /dashboard"
    }

# Daily Morning Summary (Step 2 - 8:30 AM IST)
def send_morning_summary():
    signals = get_live_signals()
    high_signals = [s for s in signals if s["severity"] == "HIGH"]
    msg = f"🌅 <b>NEXUS Daily Morning Summary</b>\n\nDate: {datetime.now().strftime('%Y-%m-%d')}\nTotal Signals: {len(signals)}\nHIGH Alerts: {len(high_signals)}\n\n"
    for s in high_signals[:5]:
        msg += f"{s['symbol']} — {s['type']} | {s['action']} {s['size']} | Edge: {s['edge']}\n"
    send_alert(msg)

def send_alert(message):
    if TELEGRAM_TOKEN and TELEGRAM_CHAT_ID:
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        requests.post(url, json={"chat_id": TELEGRAM_CHAT_ID, "text": message, "parse_mode": "HTML"})

scheduler = BackgroundScheduler()
scheduler.add_job(send_morning_summary, 'cron', hour=8, minute=30, timezone="Asia/Kolkata")
scheduler.start()

@app.on_event("startup")
async def startup():
    send_alert("✅ <b>NEXUS AI — Steps 1-4 Activated</b>\nBeautiful Dashboard + Daily 8:30 AM Summary Active")
