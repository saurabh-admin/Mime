# options_handler.py
import yfinance as yf

def add_options_data(signal):
    """Adds IV, Delta and suggested option. Called separately from core model."""
    symbol = signal['symbol']
    spot = signal['close']
    
    try:
        ticker = yf.Ticker(symbol)
        expiry = ticker.options[0]                    # nearest weekly expiry
        chain = ticker.option_chain(expiry)
        
        # Find closest ATM strike
        atm_strike = min(chain.calls['strike'], key=lambda x: abs(x - spot))
        
        # IV (average call + put)
        call_iv = chain.calls[chain.calls['strike'] == atm_strike]['impliedVolatility'].values[0]
        put_iv = chain.puts[chain.puts['strike'] == atm_strike]['impliedVolatility'].values[0]
        iv = round((call_iv + put_iv) / 2 * 100, 1)
        
        # Approximate Delta for ATM
        delta = round(0.5 + (spot - atm_strike) / (spot * 0.12), 2)
        delta = max(0.15, min(0.85, delta))
        
        option_type = "CE" if signal['action'] == "BUY" else "PE"
        suggested_option = f"{symbol.replace('.NS','').replace('^','')}{expiry.replace('-','')}{int(atm_strike)}{option_type}"
        
        signal['iv'] = iv
        signal['delta'] = delta
        signal['suggested_option'] = suggested_option
        
    except:
        signal['iv'] = '-'
        signal['delta'] = '-'
        signal['suggested_option'] = '-'
    
    return signal
