from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from datetime import datetime

# Core NEXUS
from signal_generator import generate_signals
from options_handler import add_options_data

# Aether v3.1
from aether_options_model import AetherOptionsTrader

# QuantEngine v1.0
from quant_engine import QuantEngine

# Advanced Models
from advanced_models import AdvancedModelsEngine

# ECS Crypto Model (new)
from ecs_crypto_model import ECSCryptoModel

from core_nexus_v3 import generate_signals   # This overrides the old one

app = FastAPI(title="NEXUS AI Glitch Trader")

# Initialize all models separately
aether_trader = AetherOptionsTrader(account_size=200000)
advanced_engine = AdvancedModelsEngine()
ecs_crypto = ECSCryptoModel()

# Core Dashboard
@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard():
    signals = generate_signals()
    signals = [add_options_data(s) for s in signals]
    # (your beautiful dashboard code remains here)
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
        </style>
    </head>
    <body class="p-8">
        <h1 class="text-4xl font-bold">NEXUS AI Glitch Trader</h1>
        <p class="text-emerald-400">Core + Aether v3.1 + QuantEngine + Advanced Models + ECS Crypto (all separate)</p>
    </body>
    </html>
    """
    return html

@app.get("/signals")
def get_signals():
    signals = generate_signals()
    signals = [add_options_data(s) for s in signals]
    return {"date": datetime.now().strftime("%Y-%m-%d %H:%M IST"), "signals": signals}

# Aether v3.1
@app.get("/aether-v3")
def aether_v3():
    nifty = aether_trader.generate_signal("NIFTY")
    bank = aether_trader.generate_signal("BANKNIFTY")
    return {"nifty": nifty, "banknifty": bank, "message": "Aether v3.1 separate"}

# QuantEngine
@app.get("/quant-engine")
def quant_engine():
    try:
        import yfinance as yf
        prices = yf.download("^NSEI", period="2y", interval="1d")['Close'].values
        market = prices
        engine = QuantEngine(prices, market, "NIFTY")
        results = engine.run_all(verbose=False)
        return {"results": results, "message": "QuantEngine v1.0 separate"}
    except Exception as e:
        return {"error": str(e)}

# Advanced Models
@app.get("/advanced-models")
def advanced_models():
    try:
        import yfinance as yf
        prices = yf.download("^NSEI", period="2y", interval="1d")['Close'].values
        returns = np.diff(np.log(prices))
        results = advanced_engine.run_full_analysis(prices, returns)
        return {"results": results, "message": "Advanced Models separate"}
    except Exception as e:
        return {"error": str(e)}

# ECS Crypto Model (new)
@app.get("/ecs-crypto")
def ecs_crypto():
    """Dedicated endpoint for ECS Crypto Model (Deribit GEX + Skew)"""
    btc = ecs_crypto.generate_signal("BTC")
    eth = ecs_crypto.generate_signal("ETH")
    return {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M IST"),
        "btc": btc,
        "eth": eth,
        "message": "ECS Crypto Model - Expected Convexity Skew (completely separate)"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
