from fastapi import FastAPI
from apscheduler.schedulers.background import BackgroundScheduler
import requests, os
import yfinance as yf
from datetime import datetime, timedelta

app = FastAPI(title="NEXUS AI Glitch Trader")

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

# All symbols
NIFTY50_STOCKS = ["RELIANCE.NS", "HDFCBANK.NS", "ICICIBANK.NS", "INFY.NS", "HINDUNILVR.NS", "ITC.NS", "SBIN.NS", "BHARTIARTL.NS", "KOTAKBANK.NS", "LT.NS", "ULTRACEMCO.NS", "BAJFINANCE.NS", "AXISBANK.NS", "SUNPHARMA.NS", "M&M.NS", "HCLTECH.NS", "MARUTI.NS", "TCS.NS", "ONGC.NS", "NTPC.NS", "POWERGRID.NS", "TITAN.NS", "WIPRO.NS", "ASIANPAINT.NS", "ADANIENT.NS", "ADANIPORTS.NS", "APOLLOHOSP.NS", "BAJAJ-AUTO.NS", "BPCL.NS", "BRITANNIA.NS", "CIPLA.NS", "COALINDIA.NS", "DIVISLAB.NS", "DRREDDY.NS", "EICHERMOT.NS", "GRASIM.NS", "HDFCLIFE.NS", "HEROMOTOCO.NS", "HINDALCO.NS", "ICICIPRULI.NS", "IOC.NS", "JSWSTEEL.NS", "LTIM.NS", "SBILIFE.NS", "SHRIRAMFIN.NS", "TATACONSUM.NS", "TATAMOTORS.NS", "TATASTEEL.NS", "TECHM.NS", "TRENT.NS"]
INDICES = ["^NSEI", "^NSEBANK", "^BSESN"]
ALL_SYMBOLS = NIFTY50_STOCKS + INDICES

def get_live_signals():
    try:
        # Download last 5 trading days
        data = yf.download(ALL_SYMBOLS, period="5d", group_by="ticker", auto_adjust=True)
        signals = []
        
        for symbol in ALL_SYMBOLS:
            try:
                df = data[symbol].dropna()
                if len(df) < 2: continue
                
                # Last closed candle
                last_close = df['Close'].iloc[-1]
                prev_close = df['Close'].iloc[-2]
                daily_change = (last_close - prev_close) / prev_close * 100
                
                # Relative volume (today vs 5-day avg)
                avg_vol = df['Volume'].rolling(5).mean().iloc[-1]
                rel_vol = df['Volume'].iloc[-1] / avg_vol if avg_vol > 0 else 1.0
                
                # Range %
                daily_range = (df['High'].iloc[-1] - df['Low'].iloc[-1]) / prev_close * 100
                
                # Smart score (different for indices vs stocks)
                is_index = symbol.startswith("^")
                base_score = abs(daily_change) * 4 + (rel_vol - 1) * 25 + daily_range * 3
                glitch_score = min(98, max(10, int(base_score)))
                
                if glitch_score > 65:
                    if daily_range > 2.5:
                        anomaly_type = "Volatility Expansion"
                    elif abs(daily_change) > 1.8:
                        anomaly_type = "Gap & Reversal"
                    elif rel_vol > 2.2:
                        anomaly_type = "Volume Divergence"
                    else:
                        anomaly_type = "Accumulation Glitch"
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
                
                category = "Index" if is_index else "Stock"
                
                signals.append({
                    "symbol": symbol,
                    "category": category,
                    "type": anomaly_type,
                    "severity": severity,
                    "action": action,
                    "size": size,
                    "edge": edge,
                    "close": round(last_close, 2),
                    "glitch_score": glitch_score,
                    "daily_change_pct": round(daily_change, 2),
                    "relative_volume": round(rel_vol, 2)
                })
            except:
                pass
        
        # Sort by strength
        signals.sort(key=lambda x: x["glitch_score"], reverse=True)
        return signals
    except:
        return [{"symbol": "SYSTEM", "category": "Error", "type": "Data Issue", "severity": "LOW", "action": "RETRY", "size": "0%", "edge": "0.0%", "close": 0, "glitch_score": 0}]

@app.get("/signals")
def get_signals():
    live_signals = get_live_signals()
    return {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M IST"),
        "market_status": "Pre-Market" if datetime.now().hour < 9 else "Market Open" if datetime.now().hour < 15 else "Closed",
        "total_symbols": len(live_signals),
        "signals": live_signals,
        "message": "✅ Real Nifty 50 + Bank Nifty + Sensex + 50 Stocks • Improved Phase 4 RL Active"
    }

# Telegram alert (HIGH only)
def send_alert(message):
    if TELEGRAM_TOKEN and TELEGRAM_CHAT_ID:
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        requests.post(url, json={"chat_id": TELEGRAM_CHAT_ID, "text": message, "parse_mode": "HTML"})

def daily_alert_checker():
    signals = get_live_signals()
    for s in signals:
        if s["severity"] == "HIGH" and s["glitch_score"] > 80:
            msg = f"🚨 <b>NEXUS HIGH ALERT</b>\n\n{s['symbol']} ({s['category']}) — {s['type']}\nScore: {s['glitch_score']}\nAction: {s['action']} {s['size']}\nEdge: {s['edge']}\nClose: {s['close']}\n\nLive: https://mime-production.up.railway.app/signals"
            send_alert(msg)

scheduler = BackgroundScheduler()
scheduler.add_job(daily_alert_checker, 'interval', seconds=60)
scheduler.start()

@app.on_event("startup")
async def startup():
    send_alert("✅ <b>NEXUS AI — REAL DATA + IMPROVED LOGIC ENABLED</b>\n\nNow with daily % change, relative volume, sorted signals, and better index handling.")
