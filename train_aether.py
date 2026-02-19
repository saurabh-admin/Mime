# train_aether.py
# Trains the Aether Options Model with 5 years of historical data
# Run this once on your local machine or Google Colab

import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import pickle
import os
from tqdm import tqdm

print("Downloading 5 years of 15m data for NIFTY and Bank Nifty...")

# Download historical 15m data
symbols = ['^NSEI', '^NSEBANK']
data = {}

for symbol in symbols:
    df = yf.download(symbol, period="5y", interval="15m", auto_adjust=True)
    df = df.dropna()
    data[symbol] = df
    print(f"{symbol}: {len(df)} candles downloaded")

# Feature engineering and labeling
def prepare_training_data(df):
    df = df.copy()
    df['RSI'] = 50  # placeholder
    df['CCI'] = (df['Close'] - df['Close'].rolling(20).mean()) / (0.015 * df['Close'].rolling(20).std())
    df['Wave'] = (df['Close'] - df['Close'].rolling(10).mean()) / (0.015 * df['Close'].rolling(10).std())
    df['ADX'] = 25
    df['Vol_Change'] = df['Volume'].pct_change()
    df['Price_Change'] = df['Close'].pct_change()
    df['ATR'] = (df['High'] - df['Low']).rolling(14).mean()
    
    # Label: next 5 trading days return (75 minutes ~ 1 trading day in 15m)
    df['Future_Return'] = df['Close'].pct_change(periods=5).shift(-5)
    df['Label'] = 0
    df.loc[df['Future_Return'] > 0.005, 'Label'] = 1   # Good buy
    df.loc[df['Future_Return'] < -0.005, 'Label'] = -1 # Good sell
    
    features = ['CCI', 'Wave', 'Vol_Change', 'Price_Change', 'ATR']
    X = df[features].dropna()
    y = df['Label'].loc[X.index]
    
    return X, y

print("Preparing training data...")
X_nifty, y_nifty = prepare_training_data(data['^NSEI'])
X_bank, y_bank = prepare_training_data(data['^NSEBANK'])

X
