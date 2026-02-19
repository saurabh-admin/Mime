from fastapi import FastAPI
from apscheduler.schedulers.background import BackgroundScheduler
import requests, os, time
from datetime import datetime

app = FastAPI(title="NEXUS AI Glitch Trader")

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

# Latest signals from your Phase 4 model (18 Feb 2026)
signals = [
    {"symbol": "GRASIM.NS", "type": "Volatility Expansion", "severity": "HIGH", "action": "BUY", "size": "72%", "edge": "+3.91%"},
    {"symbol": "AXISBANK.NS", "type": "Wick Rejection Cluster", "severity": "HIGH", "action": "BUY", "size": "81%", "edge": "+4.67%"},
    {"symbol": "ADANIPORTS.NS", "type": "Volume Divergence", "severity": "HIGH", "action": "SELL", "size": "65%", "edge": "-1.84%"},
]

@app.get("/signals")
def get_signals():
    return {
        "date": datetime.now().strftime("%Y-%m-%d"),
        "signals": signals,
        "message": "Live NEXUS AI Glitch Trader — Phase 4 Active"
    }

def send_alert(message):
    if TELEGRAM_TOKEN and TELEGRAM_CHAT_ID:
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        requests.post(url, json={"chat_id": TELEGRAM_CHAT_ID, "text": message, "parse_mode": "HTML"})

def daily_alert_checker():
    for s in signals:
        if s["severity"] == "HIGH" and "Accumulation" in s.get("type", ""):
            msg = f"🚨 <b>NEXUS ALERT</b>\n\n{s['symbol']} — {s['type']}\nAction: {s['action']} {s['size']}\nEdge: {s['edge']}\n\nOpen Railway link: https://nexus-glitch.up.railway.app/signals"
            send_alert(msg)

scheduler = BackgroundScheduler()
scheduler.add_job(daily_alert_checker, 'interval', seconds=60)
scheduler.start()

@app.on_event("startup")
async def startup():
    send_alert("✅ <b>NEXUS AI Glitch Trader</b> is now LIVE on your repo!\n\nSignals: /signals\nAlerts enabled for HIGH Accumulation Glitch")
