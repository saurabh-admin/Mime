from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from datetime import datetime

# ================== CORE NEXUS MODEL ==================
from signal_generator import generate_signals
from options_handler import add_options_data

# ================== AETHER v3.0 — 100% SEPARATE ==================
from aether_options_model import AetherOptionsTrader

app = FastAPI(title="NEXUS AI Glitch Trader")

# Initialize Aether v3.0 separately
aether_trader = AetherOptionsTrader(account_size=200000)   # you can change size

# Core Dashboard (unchanged)
@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard():
    signals = generate_signals()
    signals = [add_options_data(s) for s in signals]
    # (your beautiful dashboard code remains here)
    # ... (paste your existing dashboard code here if you want)
    return "<h1>NEXUS Core Dashboard</h1><p>Aether v3 is separate at /aether-v3</p>"

@app.get("/signals")
def get_signals():
    signals = generate_signals()
    signals = [add_options_data(s) for s in signals]
    return {"date": datetime.now().strftime("%Y-%m-%d %H:%M IST"), "signals": signals}

# ====================== AETHER v3.0 DEDICATED ENDPOINT ======================
@app.get("/aether-v3")
def aether_v3():
    """100% separate AetherTrader v3.0 for Naked Options"""
    nifty = aether_trader.generate_signal("NIFTY")
    bank = aether_trader.generate_signal("BANKNIFTY")
    return {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M IST"),
        "nifty": nifty,
        "banknifty": bank,
        "message": "AetherTrader v3.0 - Dedicated Naked Options Model (completely separate)"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
