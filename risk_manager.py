# risk_manager.py
from config import INITIAL_CAPITAL, MAX_RISK_PER_TRADE

def calculate_position_size(signal, current_capital=INITIAL_CAPITAL):
    risk_amount = current_capital * MAX_RISK_PER_TRADE
    # Simple fixed size for now (you can improve later)
    return signal["size"]
