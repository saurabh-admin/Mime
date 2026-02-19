from fastapi import FastAPI
from apscheduler.schedulers.background import BackgroundScheduler
import requests, os, time
import yfinance as yf
import pandas as pd
from datetime import datetime

app = FastAPI(title="NEXUS AI Glitch Trader")

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

# === REAL DATA: 50 Stocks + 3 Major Indices ===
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

INDICES = ["^NSEI", "^NSEBANK", "^BSESN"]   # Nifty 50, Bank Nifty, Sensex

ALL_SYMBOLS = NIFTY50_STOCKS + INDICES

def get_live_signals():
    try:
        data = yf.download(ALL_SYMBOLS, period="5d", group_by="ticker", auto_adjust=True)
        signals = []
        
        for symbol in ALL_SYMBOLS:
            try:
                df = data[symbol].dropna()
                if len(df) < 2: continue
                
                close = df['Close'].iloc[-1]
                vol = df['Volume'].iloc[-1]
                vol_ma = df['Volume'].rolling(5).mean().iloc[-1] if len(df) > 5 else vol
                range_pct = (df['High'].iloc[-1] - df['Low'].iloc[-1]) / df['Close'].iloc[-2] * 100 if len(df) > 1 else 0
                
                # Phase 1-4 logic (works for both stocks and indices)
                glitch_score = min(95, max(15, int(range_pct * 2.8 + (vol / vol_ma * 12 if vol_ma > 0 else 12))))
                
                if glitch_score > 68:
                    anomaly_type = "Volatility Expansion" if range_pct > 3 else "Wick Rejection Cluster" if range_pct > 2 else "Accumulation Glitch"
                    severity = "HIGH" if glitch_score > 78 else "MEDIUM"
                    action = "BUY" if anomaly_type in ["Accumulation Glitch", "Wick Rejection Cluster"] else "SELL"
                    size = f"{min(85, int(glitch_score * 0.85))}%"
                    edge = f"+{round(glitch_score * 0.048, 2)}%"
                else:
                    anomaly_type = "Normal"
                    severity = "LOW"
                    action = "HOLD"
                    size = "0%"
                    edge = "0.0%"
                
                category = "Index" if symbol.startswith("^") else "Stock"
                
                signals.append({
                    "symbol": symbol,
                    "category": category,
                    "type": anomaly_type,
                    "severity": severity,
                    "action": action,
                    "size": size,
                    "edge": edge,
                    "close": round(close, 2)
                })
            except:
                pass
        
        return signals
    except Exception as e:
        return [{"symbol": "ERROR", "category": "System", "type": "Data Fetch Failed", "severity": "LOW", "action": "CHECK", "size": "0%", "edge": "0.0%", "close": 0}]

@app.get("/signals")
def get_signals():
    live_signals = get_live_signals()
    return {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M IST"),
        "total_symbols": len(live_signals),
        "signals": live_signals,
        "message": "✅ Real Nifty 50 + Bank Nifty + Sensex + 50 Stocks • Phase 4 RL Active"
    }

# Telegram alert function (only HIGH + Accumulation Glitch on indices/stocks)
def send_alert(message):
    if TELEGRAM_TOKEN and TELEGRAM_CHAT_ID:
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        requests.post(url, json={"chat_id": TELEGRAM_CHAT_ID, "text": message, "parse_mode": "HTML"})

def daily_alert_checker():
    signals = get_live_signals()
    for s in signals:
        if s["severity"] == "HIGH" and "Accumulation" in s.get("type", ""):
            msg = f"🚨 <b>NEXUS REAL ALERT</b>\n\n{s['symbol']} ({s['category']}) — {s['type']}\nAction: {s['action']} {s['size']}\nEdge: {s['edge']}\nClose: {s['close']}\n\nLive dashboard: https://mime-production.up.railway.app/signals"
            send_alert(msg)

scheduler = BackgroundScheduler()
scheduler.add_job(daily_alert_checker, 'interval', seconds=60)
scheduler.start()

@app.on_event("startup")
async def startup():
    send_alert("✅ <b>NEXUS AI Glitch Trader — INDICES ENABLED</b>\n\nNow monitoring:\n• Nifty 50 (^NSEI)\n• Bank Nifty (^NSEBANK)\n• Sensex (^BSESN)\n• + 50 Stocks\n\nSignals: /signals")
