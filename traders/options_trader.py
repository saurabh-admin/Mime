# traders/options_trader.py
from risk_manager import calculate_position_size

def execute_options_trade(signal):
    size = calculate_position_size(signal)
    option_type = "CE" if signal['action'] == "BUY" else "PE"
    return f"OPTIONS: BUY {size} {signal['symbol']} {option_type} (ATM)"
