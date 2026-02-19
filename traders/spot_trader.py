# traders/spot_trader.py
from risk_manager import calculate_position_size

def execute_spot_trade(signal):
    size = calculate_position_size(signal)
    return f"SPOT: {signal['action']} {size} of {signal['symbol']}"
