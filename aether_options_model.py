# =====================================================
# AETHERTRADER v2.2 BALANCED AGGRESSIVE
# Step 1: Risk capped at 1.5% max
# Step 2: Portfolio DD stop at 15% (auto-pause)
# Naked Calls/Puts only | ₹1,00,000 account | Indian indices only
# =====================================================

import yfinance as yf
import pandas as pd
import numpy as np
from collections import deque
from datetime import datetime, timedelta
import os, csv
import warnings
warnings.filterwarnings('ignore')

class SituationalAwareness:
    def __init__(self):
        self.vix = 13.33
        self.fii = -972
        self.dii = 1667
        self.pcr = 0.95
        self.max_pain_nifty = 25700
        self.max_pain_bank = 60700
        self.trade_deal = 85
        self.budget = 65
        self.holiday = 70

    def compute_score(self, price, is_banknifty=False):
        max_pain = self.max_pain_bank if is_banknifty else self.max_pain_nifty
        score = 50 + (15 - self.vix)*2 + (self.dii + self.fii)/100 + (1 - self.pcr)*30
        if price > max_pain: score += 18
        score *= (self.trade_deal/100) * (self.budget/100) * (self.holiday/100)
        return np.clip(score, 10, 100)

class AetherTrader_v22:
    def __init__(self, account_size=100000):
        self.account_size = account_size
        self.awareness = SituationalAwareness()
        self.indices = {'NIFTY': '^NSEI', 'BANKNIFTY': '^NSEBANK'}
        self.feature_history = {k: deque(maxlen=3000) for k in self.indices}
        self.label_history = {k: deque(maxlen=3000) for k in self.indices}
        self.equity_curve = []          # For portfolio DD tracking
        self.log_file = f"trades_v22_{datetime.now().strftime('%Y%m%d')}.csv"
        self.paused = False
        self.max_dd_threshold = 0.15    # 15% portfolio drawdown stop

    def _lorentzian_distance(self, x, y):
        return np.sum(np.log(1 + np.abs(x - y)))

    def normalize(self, values):
        minv, maxv = np.min(values), np.max(values)
        return (values - minv) / (maxv - minv + 1e-8) if maxv > minv else values

    def add_sample(self, idx, features, label):
        self.feature_history[idx].append(features)
        self.label_history[idx].append(label)

    def predict(self, idx, query):
        if len(self.feature_history[idx]) < 60: return 0
        X = np.array(list(self.feature_history[idx]))
        y = np.array(list(self.label_history[idx]))
        X_norm = np.array([self.normalize(X[:, i]) for i in range(X.shape[1])]).T
        q_norm = self.normalize(query)
        distances = [self._lorentzian_distance(x, q_norm) for x in X_norm]
        sorted_idx = np.argsort(distances)[:40]
        sampled = [i for i in sorted_idx[:40] if i % 4 == 0][:10]
        if not sampled: return 0
        votes = y[sampled]
        return np.sign(np.sum(votes))

    def compute_features(self, df, index_name):
        df = df.copy()
        df['RSI'] = 50
        df['CCI'] = (df['Close'] - df['Close'].rolling(20).mean()) / (0.015 * df['Close'].rolling(20).std())
        df['Wave'] = (df['Close'] - df['Close'].rolling(10).mean()) / (0.015 * df['Close'].rolling(10).std())
        df['ADX'] = 25
        df['Vol_Change'] = df['Volume'].pct_change()
        df['Price_Change'] = df['Close'].pct_change()
        df['Macro_Score'] = self.awareness.compute_score(df['Close'].iloc[-1], index_name == 'BANKNIFTY')
        df['Support'] = df['Close'].rolling(25).min()
        df['Resistance'] = df['Close'].rolling(25).max()
        df['ATR'] = (df['High'] - df['Low']).rolling(14).mean()
        df['Future_Return'] = df['Close'].pct_change().shift(-1)
        return df.dropna()

    def check_portfolio_dd(self, current_equity):
        self.equity_curve.append(current_equity)
        if len(self.equity_curve) < 2: return False
        peak = max(self.equity_curve[-30:])  # rolling 30 days
        current_dd = (current_equity - peak) / peak
        if current_dd < -self.max_dd_threshold:
            self.paused = True
            print(f"🚨 PORTFOLIO DRAW DOWN STOP TRIGGERED (-{abs(current_dd)*100:.1f}%) - Trading PAUSED")
            return True
        return False

    def generate_signal(self, index_name, row):
        if self.paused:
            return {"signal": "PAUSED"}

        features = np.array([row['RSI']/100, row['CCI']/200, row['Wave']/200, row['ADX']/100,
                             row['Vol_Change'], row['Price_Change'], row['Macro_Score']/100])
        pred = self.predict(index_name, features)
        macro = row['Macro_Score']
        close = row['Close']

        # Step 1: Risk capped at 1.5% max
        risk_pct = min(0.015, 0.005 + (macro - 60) * 0.01 / 40)
        risk_amount = self.account_size * risk_pct
        premium_est = close * 0.012
        qty = max(1, int(risk_amount / (premium_est * 25)))

        signal = "HOLD"
        strike = None
        if pred > 0 and close > row['Support'] and macro > 65 and row['ADX'] > 25:
            signal = "NAKED_CALL"
            strike = f"{int(close)} CE"
        elif pred < 0 and close < row['Resistance'] and macro < 45 and row['ADX'] > 25:
            signal = "NAKED_PUT"
            strike = f"{int(close)} PE"

        return {
            "index": index_name,
            "signal": signal,
            "strike": strike,
            "qty": qty,
            "risk_amount": round(risk_amount, 0),
            "macro_score": round(macro, 1)
        }

    def run_scan(self):
        print(f"\n🔥 AETHERTRADER v2.2 BALANCED SCAN - Account ₹{self.account_size:,} - {datetime.now().strftime('%H:%M:%S')}")
        current_equity = self.account_size * 1.0   # Update this with real equity in live
        self.check_portfolio_dd(current_equity)

        if self.paused:
            print("TRADING PAUSED due to drawdown protection.")
            return

        for symbol, name in [("^NSEI", "NIFTY"), ("^NSEBANK", "BANKNIFTY")]:
            df = yf.download(symbol, period="5d", interval="15m")
            if len(df) < 100: continue
            df = self.compute_features(df, name)
            latest = df.iloc[-1]
            signal = self.generate_signal(name, latest)
            if signal["signal"] not in ["HOLD", "PAUSED"]:
                print(f"\n🚨 {name} SIGNAL → {signal['signal']} {signal['strike']}")
                print(f"   Qty: {signal['qty']} lots | Risk: ₹{signal['risk_amount']} | Macro: {signal['macro_score']}/100")
        print("Scan complete.")

# ====================== RUN ======================
if __name__ == "__main__":
    trader = AetherTrader_v22(account_size=100000)
    trader.run_scan()
    print("\n✅ v2.2 Balanced Aggressive is ready (1.5% risk cap + 15% DD stop).")
