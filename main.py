from fastapi import FastAPI
from fastapi.responses import HTMLResponse
import yfinance as yf
import requests
import os
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler
from aether_options_model import AetherOptionsTrader
aether_trader = AetherOptionsTrader(account_size=100000)

app = FastAPI(title="NEXUS AI Glitch Trader")

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

# All symbols (Stocks + Indices)
NIFTY50_STOCKS = [
    "RELIANCE.NS", "HDFCBANK.NS", "ICICIBANK.NS", "INFY.NS", "HINDUNILVR.NS",
    "ITC.NS", "SBIN.NS", "BHARTIARTL.NS", "KOTAKBANK.NS", "LT.NS",
    "ULTRACEMCO.NS", "BAJFINANCE.NS", "AXISBANK.NS", "SUNPHARMA.NS", "M&M.NS",
    "HCLTECH.NS", "MARUTI.NS", "TCS.NS", "ONGC.NS", "NTPC.NS",
    "POWERGRID.NS", "TITAN.NS", "WIPRO.NS", "ASIANPAINT.NS", "ADANIENT.NS",
    "ADANIPORTS.NS", "APOLLOHOSP.NS", "BAJAJ-AUTO.NS", "BPCL.NS", "BRITANNIA.NS",
    "CIPLA.NS", "COALINDIA.NS", "DIVISLAB.NS", "DRREDDY.NS", "EICHERMOT.NS",
    "GRASIM.NS", "HDFCLIFE.NS", "HEROMOTOCO.NS", "HINDALCO.NS", "ICICIPRULI.NS",
    "IOC.NS", "JSWSTEEL.NS", "LTIM.NS", "SBILIFE.NS", "SHRIRAMFIN.NS",
    "TATACONSUM.NS", "TATAMOTORS.NS", "TATASTEEL.NS", "TECHM.NS", "TRENT.NS"
]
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
                
                last = df.iloc[-1]
                prev = df.iloc[-2]
                daily_change = (last['Close'] - prev['Close']) / prev['Close'] * 100
                avg_vol = df['Volume'].rolling(5).mean().iloc[-1]
                rel_vol = last['Volume'] / avg_vol if avg_vol > 0 else 1.0
                daily_range = (last['High'] - last['Low']) / prev['Close'] * 100

                score = abs(daily_change) * 4 + (rel_vol - 1) * 25 + daily_range * 3
                score = min(98, max(10, int(score)))

                if score > 65:
                    typ = "Volatility Expansion" if daily_range > 2.5 else "Accumulation Glitch"
                    sev = "HIGH" if score > 82 else "MEDIUM"
                    action = "BUY" if daily_change > 0 else "SELL"
                    size = f"{min(88, int(score * 0.82))}%"
                    edge = f"{daily_change:+.2f}%"
                else:
                    typ = "Normal"
                    sev = "LOW"
                    action = "HOLD"
                    size = "0%"
                    edge = f"{daily_change:+.2f}%"

                signals.append({
                    "symbol": symbol,
                    "type": typ,
                    "severity": sev,
                    "action": action,
                    "size": size,
                    "edge": edge,
                    "close": round(last['Close'], 2),
                    "score": score
                })
            except:
                pass
        signals.sort(key=lambda x: x["score"], reverse=True)
        return signals
    except:
        return [{"symbol": "SYSTEM", "type": "Error", "severity": "LOW", "action": "HOLD", "size": "0%", "edge": "0.0%", "close": 0, "score": 0}]

# === BEAUTIFUL DASHBOARD ===
@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard():
    signals = get_live_signals()
    html = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>NEXUS AI Glitch Trader</title>
        <script src="https://cdn.tailwindcss.com"></script>
        <style>
            body {{ background-color: #0f172a; color: #e2e8f0; font-family: system-ui, sans-serif; }}
            .high {{ background-color: #7f1d1d; }}
            .medium {{ background-color: #78350f; }}
            .low {{ background-color: #14532d; }}
        </style>
    </head>
    <body class="p-8">
        <div class="max-w-7xl mx-auto">
            <div class="flex justify-between items-center mb-10">
                <h1 class="text-4xl font-bold tracking-tight">NEXUS AI Glitch Trader</h1>
                <div class="text-right">
                    <p class="text-emerald-400 text-sm">Live Market Data</p>
                    <p class="text-xs text-gray-400">{datetime.now().strftime('%d %b %Y %H:%M IST')}</p>
                </div>
            </div>

            <div class="grid grid-cols-4 gap-6 mb-10">
                <div class="bg-slate-900 p-6 rounded-2xl">
                    <div class="text-gray-400 text-sm">Total Signals</div>
                    <div class="text-4xl font-bold text-white">{len(signals)}</div>
                </div>
                <div class="bg-slate-900 p-6 rounded-2xl">
                    <div class="text-gray-400 text-sm">HIGH Alerts</div>
                    <div class="text-4xl font-bold text-red-400">{len([s for s in signals if s['severity'] == 'HIGH'])}</div>
                </div>
                <div class="bg-slate-900 p-6 rounded-2xl">
                    <div class="text-gray-400 text-sm">Strongest Score</div>
                    <div class="text-4xl font-bold text-emerald-400">{max([s['score'] for s in signals]) if signals else 0}</div>
                </div>
                <div class="bg-slate-900 p-6 rounded-2xl">
                    <div class="text-gray-400 text-sm">Market Status</div>
                    <div class="text-4xl font-bold text-emerald-400">PRE-MARKET</div>
                </div>
            </div>

            <div class="bg-slate-900 rounded-3xl overflow-hidden border border-slate-700 shadow-2xl">
                <table class="w-full">
                    <thead class="bg-slate-800">
                        <tr>
                            <th class="px-6 py-5 text-left text-xs font-medium text-gray-400">SYMBOL</th>
                            <th class="px-6 py-5 text-left text-xs font-medium text-gray-400">TYPE</th>
                            <th class="px-6 py-5 text-left text-xs font-medium text-gray-400">SEVERITY</th>
                            <th class="px-6 py-5 text-left text-xs font-medium text-gray-400">ACTION</th>
                            <th class="px-6 py-5 text-right text-xs font-medium text-gray-400">SIZE</th>
                            <th class="px-6 py-5 text-right text-xs font-medium text-gray-400">EDGE</th>
                            <th class="px-6 py-5 text-right text-xs font-medium text-gray-400">CLOSE</th>
                            <th class="px-6 py-5 text-right text-xs font-medium text-gray-400">SCORE</th>
                        </tr>
                    </thead>
                    <tbody class="divide-y divide-slate-700">
    """
    for s in signals:
        row_class = "high" if s["severity"] == "HIGH" else "medium" if s["severity"] == "MEDIUM" else "low"
        html += f"""
                        <tr class="{row_class} hover:bg-slate-800 transition-colors">
                            <td class="px-6 py-5 font-mono font-medium">{s['symbol']}</td>
                            <td class="px-6 py-5 text-sm">{s['type']}</td>
                            <td class="px-6 py-5"><span class="px-4 py-1 rounded-full text-xs font-semibold">{s['severity']}</span></td>
                            <td class="px-6 py-5 font-semibold text-emerald-400">{s['action']}</td>
                            <td class="px-6 py-5 text-right font-mono font-medium">{s['size']}</td>
                            <td class="px-6 py-5 text-right font-mono text-emerald-400">{s['edge']}</td>
                            <td class="px-6 py-5 text-right font-mono">{s['close']}</td>
                            <td class="px-6 py-5 text-right font-bold text-lg">{s['score']}</td>
                        </tr>
        """
    html += """
                    </tbody>
                </table>
            </div>

            <div class="text-center text-xs text-gray-500 mt-10">
                NEXUS AI Glitch Trader • Phase 4 RL Active • Real Data • Beautiful Dashboard
            </div>
        </div>
    </body>
    </html>
    """
    return html

# Keep JSON API for compatibility
@app.get("/signals")
def get_signals():
    signals = get_live_signals()
    return {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M IST"),
        "signals": signals,
        "message": "✅ Real Data + New Beautiful Dashboard Active"
    }

def send_alert(message):
    if TELEGRAM_TOKEN and TELEGRAM_CHAT_ID:
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        requests.post(url, json={"chat_id": TELEGRAM_CHAT_ID, "text": message, "parse_mode": "HTML"})

@app.on_event("startup")
async def startup():
    send_alert("✅ <b>NEXUS AI — New Beautiful Dashboard Activated</b>")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
    
@app.get("/aether-options")
def aether_options():
    nifty = aether_trader.generate_signal("NIFTY")
    bank = aether_trader.generate_signal("BANKNIFTY")
    return {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M IST"),
        "nifty": nifty,
        "banknifty": bank
    }

# ====================== AETHER OPTIONS - COMPLETELY SEPARATE MODEL ======================
@app.get("/aether-options")
def aether_options():
    """Dedicated endpoint for AetherTrader v2.3 - Naked Options only"""
    nifty = aether_trader.generate_signal("NIFTY")
    bank = aether_trader.generate_signal("BANKNIFTY")
    return {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M IST"),
        "nifty": nifty,
        "banknifty": bank,
        "message": "AetherTrader v2.3 - Dedicated Naked Options Model (100% separate from core)"
    }
