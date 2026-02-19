# aether_options_model.py
from datetime import datetime
import yfinance as yf
import pandas as pd
import numpy as np
from collections import deque

class AetherOptionsTrader:
    def __init__(self, account_size=100000):
        self.account_size = account_size
        self.feature_history = deque(maxlen=3000)
        self.label_history = deque(maxlen=3000)
        self.trade_log = []

    def _lorentzian_distance(self, x, y):
        return np.sum(np.log(1 + np.abs(x - y)))

    def normalize(self, values):
        minv, maxv = np.min(values), np.max(values)
        return (values - minv) / (maxv - minv + 1e-8) if maxv > minv else values

    def add_sample(self, features, label):
        self.feature_history.append(features)
        self.label_history.append(label)

    def predict(self, query_features):
        if len(self.feature_history) < 60:
            return 0
        X = np.array(list(self.feature_history))
        y = np.array(list(self.label_history))
        X_norm = np.array([self.normalize(X[:, i]) for i in range(X.shape[1])]).T
        q_norm = self.normalize(query_features)
        distances = [self._lorentzian_distance(x, q_norm) for x in X_norm]
        sorted_idx = np.argsort(distances)[:40]
        sampled = [i for i in sorted_idx[:40] if i % 4 == 0][:10]
        if not sampled:
            return 0
        votes = y[sampled]
        return np.sign(np.sum(votes))

    def compute_features(self, df):
        df = df.copy()
        df['RSI'] = 50
        df['CCI'] = (df['Close'] - df['Close'].rolling(20).mean()) / (0.015 * df['Close'].rolling(20).std())
        df['Wave'] = (df['Close'] - df['Close'].rolling(10).mean()) / (0.015 * df['Close'].rolling(10).std())
        df['ADX'] = 25
        df['Vol_Change'] = df['Volume'].pct_change()
        df['Price_Change'] = df['Close'].pct_change()
        df['Support'] = df['Close'].rolling(25).min()
        df['Resistance'] = df['Close'].rolling(25).max()
        df['Future_Return'] = df['Close'].pct_change().shift(-1)
        return df.dropna()

    def generate_signal(self, row):
        # This is the core signal logic from our merged algo
        features = np.array([row['RSI']/100, row['CCI']/200, row['Wave']/200, row['ADX']/100,
                             row['Vol_Change'], row['Price_Change']])
        pred = self.predict(features)
        close = row['Close']

        if pred > 0 and close > row['Support']:
            return {"signal": "NAKED_CALL", "strike": f"{int(close)} CE", "qty": 4}
        elif pred < 0 and close < row['Resistance']:
            return {"signal": "NAKED_PUT", "strike": f"{int(close)} PE", "qty": 4}
        return {"signal": "HOLD"}
