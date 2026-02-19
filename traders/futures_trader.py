# traders/futures_trader.py
from risk_manager import calculate_position_size

def execute_futures_trade(signal):
    size = calculate_position_size(signal)
    return f"FUTURES: {signal['action']} {size} of {signal['symbol']}FUT"
