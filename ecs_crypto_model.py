# ecs_crypto_model.py
# ECS Crypto Model — Expected Convexity Skew System (Deribit)
# 100% separate from all other models

import requests
import pandas as pd
import numpy as np
from datetime import datetime
from scipy.stats import norm
import time

def bs_gamma(S, K, T, r, sigma, is_call=True):
    """Black-Scholes Gamma"""
    if T <= 0 or sigma <= 0:
        return 0.0
    d1 = (np.log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
    return norm.pdf(d1) / (S * sigma * np.sqrt(T))

class ECSCryptoModel:
    """Expected Convexity Skew (ECS) System for BTC & ETH"""
    
    def __init__(self):
        self.gex_hist = []
        self.skew_hist = []
        self.last_signal_time = None
    
    def fetch_deribit_gex_skew(self, currency="BTC"):
        """Fetch live option chain and compute GEX + Skew"""
        try:
            url = f"https://www.deribit.com/api/v2/public/get_book_summary_by_currency?currency={currency}&kind=option"
            data = requests.get(url, timeout=15).json()["result"]
            
            if not data:
                return 0, 0, 100000  # fallback
                
            S = data[0].get("underlying_price", 100000)
            now = datetime.utcnow().timestamp()
            rows = []
            
            for item in data:
                name = item.get("instrument_name", "")
                parts = name.split("-")
                if len(parts) != 5:
                    continue
                    
                expiry_str, strike_str, typ = parts[2], parts[3], parts[4]
                try:
                    expiry = datetime.strptime(expiry_str, "%d%b%y").timestamp()
                    strike = float(strike_str)
                except:
                    continue
                    
                T = max((expiry - now) / (365 * 24 * 3600), 0.001)
                iv = item.get("mark_iv", 0) / 100
                oi = item.get("open_interest", 0)
                
                gamma = bs_gamma(S, strike, T, 0.05, iv, typ == "C")
                
                rows.append({
                    "strike": strike,
                    "T": T,
                    "iv": iv,
                    "oi": oi,
                    "is_call": typ == "C",
                    "gamma": gamma
                })
            
            df = pd.DataFrame(rows)
            if df.empty:
                return 0, 0, S
            
            # Net GEX (USD per 1% move)
            df["gex_contrib"] = df["gamma"] * df["oi"] * S**2 * 0.01 * (1 if df["is_call"] else -1)
            net_gex = df["gex_contrib"].sum()
            
            # Skew (ATM put IV - call IV)
            atm = df.iloc[(df["strike"] - S).abs().argsort()[:30]]
            skew = atm[atm["is_call"] == False]["iv"].mean() - atm[atm["is_call"] == True]["iv"].mean()
            
            return net_gex, skew, S
            
        except Exception as e:
            print(f"[ECS] Fetch error: {e}")
            return 0, 0, 100000
    
    def generate_signal(self, currency="BTC"):
        """Generate ECS signal"""
        gex, skew, S = self.fetch_deribit_gex_skew(currency)
        
        self.gex_hist.append(gex)
        self.skew_hist.append(skew)
        
        if len(self.gex_hist) < 5:
            return {
                "signal": "HOLD",
                "reason": "Collecting history",
                "gex": gex,
                "skew": skew,
                "spot": S
            }
        
        gex_mom = gex - np.mean(self.gex_hist[-5:])
        sai = skew - np.mean(self.skew_hist[-5:])  # Skew Acceleration Index
        
        if gex_mom > 150_000_000 and sai < -0.002:
            signal = "EARLY_BULLISH"
            reason = f"GEX momentum strong positive (+{gex_mom/1e6:.0f}M) + skew compressing"
        elif gex_mom < -150_000_000 and sai > 0.002:
            signal = "EARLY_BEARISH"
            reason = f"GEX momentum strong negative ({gex_mom/1e6:.0f}M) + skew expanding"
        else:
            signal = "HOLD"
            reason = "No strong ECS signal"
        
        return {
            "timestamp": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC"),
            "currency": currency,
            "signal": signal,
            "reason": reason,
            "spot": round(S, 2),
            "net_gex": round(gex, 0),
            "gex_momentum": round(gex_mom, 0),
            "skew": round(skew, 4),
            "skew_acceleration": round(sai, 4)
        }

# Test
if __name__ == "__main__":
    ecs = ECSCryptoModel()
    print(ecs.generate_signal("BTC"))
    print(ecs.generate_signal("ETH"))
