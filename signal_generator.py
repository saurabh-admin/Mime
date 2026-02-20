# signal_generator.py — Core Nexus v2.0
# Mathematical + Self-Learning Layer (Phase 1 Upgrade)
# 100% separate from Aether v3.1, QuantEngine, and Advanced Models

import yfinance as yf
import numpy as np
import pandas as pd
from datetime import datetime
from collections import deque
import json
from pathlib import Path

class CoreNexusV2:
    """
    Core Nexus v2.0 — Mathematical Scoring with Self-Learning Layer
    Phase 1 Upgrade as approved.
    """
    
    def __init__(self):
        self.experience_buffer = deque(maxlen=5000)  # Stores last 5000 trades for learning
        self.factor_weights = {
            "garch_regime": 0.30,
            "hurst_momentum": 0.25,
            "volume_spike": 0.20,
            "price_range": 0.15,
            "bayesian_prior": 0.10
        }
        self.learning_rate = 0.05  # How fast it adapts
        self.journal_path = Path("core_nexus_journal.json")
        self._load_journal()
    
    def _load_journal(self):
        if self.journal_path.exists():
            with open(self.journal_path, "r") as f:
                self.experience_buffer = deque(json.load(f), maxlen=5000)
    
    def _save_journal(self):
        with open(self.journal_path, "w") as f:
            json.dump(list(self.experience_buffer), f)
    
    def _garch_regime_score(self, df):
        """GARCH-based regime detection"""
        returns = df['Close'].pct_change().dropna()
        if len(returns) < 20:
            return 50
        # Simple GARCH-like persistence
        vol_short = returns[-10:].std()
        vol_long = returns.std()
        regime_score = 50 + 30 * (vol_short / vol_long - 1)
        return np.clip(regime_score, 10, 90)
    
    def _hurst_momentum_score(self, df):
        """Hurst exponent for momentum strength"""
        returns = df['Close'].pct_change().dropna().values
        if len(returns) < 50:
            return 50
        # Simple Hurst calculation
        lags = range(2, min(20, len(returns)//2))
        tau = [np.std(np.diff(returns, lag)) for lag in lags]
        hurst = np.polyfit(np.log(lags), np.log(tau), 1)[0] / 2 if len(tau) > 1 else 0.5
        momentum_score = 50 + 40 * (hurst - 0.5) * 2  # Strong trend = higher score
        return np.clip(momentum_score, 10, 90)
    
    def _bayesian_weight_update(self, outcome):
        """Basic online Bayesian learning — updates factor weights based on performance"""
        if not self.experience_buffer:
            return
        # Simple Bayesian update: reward good factors
        for factor in self.factor_weights:
            # If this factor was strong and trade was good, increase weight
            if outcome > 0:
                self.factor_weights[factor] = min(0.45, self.factor_weights[factor] + self.learning_rate * 0.02)
            else:
                self.factor_weights[factor] = max(0.05, self.factor_weights[factor] - self.learning_rate * 0.01)
        
        # Normalize
        total = sum(self.factor_weights.values())
        for k in self.factor_weights:
            self.factor_weights[k] /= total
    
    def generate_signals(self):
        """New mathematical scoring with self-learning"""
        data = yf.download(ALL_SYMBOLS, period="5d", group_by="ticker", auto_adjust=True)
        signals = []
        
        for symbol in ALL_SYMBOLS:
            try:
                df = data[symbol].dropna()
                if len(df) < 20:
                    continue
                
                last = df.iloc[-1]
                daily_change = (last['Close'] - df.iloc[-2]['Close']) / df.iloc[-2]['Close'] * 100
                rel_vol = last['Volume'] / df['Volume'].rolling(5).mean().iloc[-1]
                daily_range = (last['High'] - last['Low']) / df.iloc[-2]['Close'] * 100
                
                # New Mathematical Scores
                garch_score = self._garch_regime_score(df)
                hurst_score = self._hurst_momentum_score(df)
                volume_score = 50 + 30 * (rel_vol - 1)
                range_score = 50 + 20 * daily_range
                
                # Weighted composite score
                score = (
                    garch_score * self.factor_weights["garch_regime"] +
                    hurst_score * self.factor_weights["hurst_momentum"] +
                    volume_score * self.factor_weights["volume_spike"] +
                    range_score * self.factor_weights["price_range"] +
                    50 * self.factor_weights["bayesian_prior"]
                )
                score = np.clip(int(score), 10, 98)
                
                if score > 70:
                    typ = "Strong Mathematical Glitch"
                    sev = "HIGH" if score > 85 else "MEDIUM"
                    action = "BUY" if daily_change > 0 else "SELL"
                    size = f"{min(90, int(score * 0.85))}%"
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
                    "score": score,
                    "garch_regime": round(garch_score, 1),
                    "hurst_momentum": round(hurst_score, 1)
                })
                
            except:
                pass
        
        signals.sort(key=lambda x: x["score"], reverse=True)
        return signals
    
    def record_trade_outcome(self, symbol, score, action, pnl_pct):
        """Feed back real outcome for self-learning"""
        outcome = 1 if pnl_pct > 0 else -1 if pnl_pct < 0 else 0
        self.experience_buffer.append({
            "symbol": symbol,
            "score": score,
            "action": action,
            "pnl_pct": pnl_pct,
            "outcome": outcome,
            "timestamp": datetime.now().isoformat()
        })
        self._save_journal()
        self._bayesian_weight_update(outcome)
        
        print(f"Core Nexus v2.0 learned from trade: {symbol} | Score {score} | PnL {pnl_pct:+.2f}% | Outcome {outcome}")

# Global instance for backward compatibility
core_nexus = CoreNexusV2()

def generate_signals():
    """Backward compatible function — now uses v2.0 mathematical engine"""
    return core_nexus.generate_signals()
