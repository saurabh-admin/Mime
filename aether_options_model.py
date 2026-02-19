# aether_options_model.py
# AETHERTRADER v2.3 - Dedicated Naked Options Trading Model
# 100% separate from core NEXUS

import yfinance as yf
import numpy as np
from datetime import datetime

class SituationalAwareness:
    def __init__(self):
        self.vix = 13.33
        self.fii = -972
        self.dii = 1667
        self.pcr = 0.95
        self.max_pain_nifty = 25700
        self.max_pain_bank = 60700

    def update_live(self):
        try:
            self.vix = round(yf.download("^INDIAVIX", period="1d")['Close'].iloc[-1], 2)
        except:
            self.vix = 13.33

    def compute_score(self, price, is_banknifty=False, pcr=0.95, max_pain=25700):
        score = 50 + (15 - self.vix) * 2 + (self.dii + self.fii) / 100 + (1 - pcr) * 30
        if price > max_pain:
            score += 18
        return np.clip(score, 10, 100)

class AetherOptionsTrader:
    def __init__(self, account_size=100000):
        self.account_size = account_size
        self.awareness = SituationalAwareness()

    def generate_signal(self, index_name="NIFTY"):
        self.awareness.update_live()
        symbol = "^NSEI" if index_name == "NIFTY" else "^NSEBANK"

        try:
            # Get spot price safely
            spot_data = yf.download(symbol, period="1d", interval="1m", progress=False)
            if len(spot_data) == 0:
                return {"signal": "HOLD", "reason": "No spot data available"}
            
            close = spot_data['Close'].iloc[-1]

            # Safe option chain fetch
            try:
                ticker = yf.Ticker("NIFTY" if index_name == "NIFTY" else "BANKNIFTY")
                if not ticker.options:
                    raise ValueError("No options")
                expiry = ticker.options[0]
                chain = ticker.option_chain(expiry)
            except:
                return {
                    "index": index_name,
                    "signal": "HOLD",
                    "reason": "Option chain not available (pre-market or data delay)",
                    "macro_score": self.awareness.compute_score(close, index_name == "BANKNIFTY")
                }

            pcr = 0.95
            max_pain = 25700 if index_name == "NIFTY" else 60700

            macro_score = self.awareness.compute_score(close, index_name == "BANKNIFTY", pcr, max_pain)

            if macro_score > 75 and close > max_pain:
                signal = "NAKED_CALL"
                strike = int(max_pain) + 100
                option = f"{index_name}{expiry.replace('-','')}{strike}CE"
            elif macro_score < 45 and close < max_pain:
                signal = "NAKED_PUT"
                strike = int(max_pain) - 100
                option = f"{index_name}{expiry.replace('-','')}{strike}PE"
            else:
                signal = "HOLD"
                option = "-"

            return {
                "index": index_name,
                "signal": signal,
                "option": option,
                "qty": 1,
                "macro_score": round(macro_score, 1),
                "iv": 25.0,  # fallback
                "pcr": round(pcr, 2),
                "max_pain": int(max_pain),
                "vix": self.awareness.vix,
                "fii_dii": self.awareness.fii + self.awareness.dii
            }

        except Exception as e:
            return {"signal": "HOLD", "reason": "Safe fallback - no signal", "macro_score": 50}

# Test
if __name__ == "__main__":
    trader = AetherOptionsTrader()
    print(trader.generate_signal("NIFTY"))
    print(trader.generate_signal("BANKNIFTY"))
