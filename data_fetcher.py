# data_fetcher.py
import yfinance as yf
from datetime import datetime

def get_latest_data():
    data = yf.download(ALL_SYMBOLS, period="5d", group_by="ticker", auto_adjust=True)
    return data
