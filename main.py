from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from datetime import datetime

# ================== CORE NEXUS MODEL (unchanged) ==================
from signal_generator import generate_signals
from options_handler import add_options_data

# ================== AETHERTRADER v3.1 — 100% SEPARATE ADAPTIVE OPTIONS MODEL ==================
from aether_options_model import AetherOptionsTrader

app = FastAPI(title="NEXUS AI Glitch Trader")

# Initialize Aether v3.1 separately (no logic shared with core)
aether_trader = AetherOptionsTrader(account_size=200000)

# ====================== CORE NEXUS DASHBOARD ======================
@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard():
    signals = generate_signals()
    signals = [add_options_data(s) for s in signals]
    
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
            <h1 class="text-4xl font-bold mb-2">NEXUS AI Glitch Trader</h1>
            <p class="text-emerald-400 mb-8">Core Model • Live • {datetime.now().strftime('%d %b %Y %H:%M IST')}</p>

            <div class="bg-slate-900 rounded-3xl overflow-hidden">
                <table class="w-full">
                    <thead class="bg-slate-800">
                        <tr>
                            <th class="px-6 py-5 text-left">SYMBOL</th>
                            <th class="px-6 py-5 text-left">TYPE</th>
                            <th class="px-6 py-5 text-left">SEVERITY</th>
                            <th class="px-6 py-5 text-left">ACTION</th>
                            <th class="px-6 py-5 text-right">SIZE</th>
                            <th class="px-6 py-5 text-right">EDGE</th>
                            <th class="px-6 py-5 text-right">CLOSE</th>
                            <th class="px-6 py-5 text-right">SCORE</th>
                        </tr>
                    </thead>
                    <tbody class="divide-y divide-slate-700">
    """
    for s in signals:
        row_class = "high" if s["severity"] == "HIGH" else "medium" if s["severity"] == "MEDIUM" else "low"
        html += f"""
                        <tr class="{row_class} hover:bg-slate-800 transition-colors">
                            <td class="px-6 py-5 font-mono font-medium">{s['symbol']}</td>
                            <td class="px-6 py-5">{s['type']}</td>
                            <td class="px-6 py-5"><span class="px-4 py-1 rounded-full text-xs font-semibold">{s['severity']}</span></td>
                            <td class="px-6 py-5 font-semibold text-emerald-400">{s['action']}</td>
                            <td class="px-6 py-5 text-right font-mono">{s['size']}</td>
                            <td class="px-6 py-5 text-right font-mono text-emerald-400">{s['edge']}</td>
                            <td class="px-6 py-5 text-right font-mono">{s['close']}</td>
                            <td class="px-6 py-5 text-right font-bold">{s['score']}</td>
                        </tr>
        """
    html += """
                    </tbody>
                </table>
            </div>
        </div>
    </body>
    </html>
    """
    return html

@app.get("/signals")
def get_signals():
    signals = generate_signals()
    signals = [add_options_data(s) for s in signals]
    return {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M IST"),
        "signals": signals,
        "message": "Core NEXUS Model"
    }

# ====================== AETHERTRADER v3.1 — 100% SEPARATE ADAPTIVE OPTIONS MODEL ======================
@app.get("/aether-v3")
def aether_v3():
    """Dedicated endpoint for AetherTrader v3.1 - Adaptive Naked Options Model"""
    nifty = aether_trader.generate_signal("NIFTY")
    bank = aether_trader.generate_signal("BANKNIFTY")
    return {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M IST"),
        "nifty": nifty,
        "banknifty": bank,
        "message": "AetherTrader v3.1 - Adaptive Naked Options Model (completely separate from core)"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
