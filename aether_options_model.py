# aether_options_model.py
# AETHERTRADER v2.3 - Dedicated Naked Options Trading Model
# Completely separate from core NEXUS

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
            pass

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
            # Get spot price
            spot_data = yf.download(symbol, period="1d", interval="1m")
            if len(spot_data) == 0:
                return {"signal": "HOLD", "reason": "No spot data"}
            
            close = spot_data['Close'].iloc[-1]

            # Get option chain with robust error handling
            try:
                ticker = yf.Ticker(symbol.replace("^NSEI", "NIFTY").replace("^NSEBANK", "BANKNIFTY"))
                if not ticker.options:
                    raise ValueError("No options available")
                expiry = ticker.options[0]
                chain = ticker.option_chain(expiry)
            except:
                return {
                    "index": index_name,
                    "signal": "HOLD",
                    "reason": "Option chain not available (pre-market or data delay)",
                    "macro_score": self.awareness.compute_score(close, index_name == "BANKNIFTY")
                }

            pcr, max_pain = self.calculate_pcr_maxpain(chain)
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
                "iv": round(chain.calls['impliedVolatility'].mean() * 100, 1) if len(chain.calls) > 0 else 25.0,
                "pcr": round(pcr, 2),
                "max_pain": int(max_pain),
                "vix": self.awareness.vix,
                "fii_dii": self.awareness.fii + self.awareness.dii
            }

        except Exception as e:
            return {"signal": "ERROR", "reason": str(e)}

    def calculate_pcr_maxpain(self, chain):
        try:
            call_vol = chain.calls['volume'].sum()
            put_vol = chain.puts['volume'].sum()
            pcr = put_vol / call_vol if call_vol > 0 else 1.0

            all_strikes = pd.concat([chain.calls, chain.puts])
            pain = all_strikes.groupby('strike')['openInterest'].sum()
            max_pain = pain.idxmax()
            return pcr, max_pain
        except:
            return 0.95, 25700

# Test
if __name__ == "__main__":
    trader = AetherOptionsTrader()
    print(trader.generate_signal("NIFTY"))
