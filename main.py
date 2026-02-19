# main.py
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
import os
from config import ALL_SYMBOLS
from signal_generator import generate_signals
from alerts import send_alert
from traders.spot_trader import execute_spot_trade
from traders.futures_trader import execute_futures_trade
from traders.options_trader import execute_options_trade

app = FastAPI(title="NEXUS AI Glitch Trader")

@app.get("/signals")
def get_signals():
    signals = generate_signals()
    return {"date": "Live", "signals": signals}

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard():
    signals = generate_signals()
    html = "<html><body><h1>NEXUS AI Dashboard</h1><table border=1>"
    for s in signals:
        html += f"<tr><td>{s['symbol']}</td><td>{s['type']}</td><td>{s['severity']}</td><td>{s['action']}</td><td>{s['size']}</td><td>{s['edge']}</td></tr>"
    html += "</table></body></html>"
    return html

@app.on_event("startup")
async def startup():
    send_alert("✅ NEXUS AI Modular Version LIVE\nSpot + Futures + Options ready")
