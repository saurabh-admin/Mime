# signal_generator.py
from config import ALL_SYMBOLS
import yfinance as yf

def generate_signals():
    data = yf.download(ALL_SYMBOLS, period="5d", group_by="ticker", auto_adjust=True)
    signals = []
    for symbol in ALL_SYMBOLS:
        try:
            df = data[symbol].dropna()
            if len(df) < 2: continue
            last = df.iloc[-1]
            prev = df.iloc[-2]
            daily_change = (last['Close'] - prev['Close']) / prev['Close'] * 100
            rel_vol = last['Volume'] / df['Volume'].rolling(5).mean().iloc[-1]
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
