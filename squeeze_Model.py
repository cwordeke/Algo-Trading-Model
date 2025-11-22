import alpaca_trade_api as tradeapi
import pandas_ta as ta
import pandas as pd
import time
from datetime import datetime

# API
API_KEY = "APIKEY"
SECRET_KEY = "SECRETKEY"
BASE_URL = "https://paper-api.alpaca.markets"

# Strategy
TICKER_LIST = ["NVDA", "TSLA", "AMD", "META", "COIN"] 
POSITION_SIZE_PER_TRADE = 20000  # $20k per trade (20% of $100k)
TAKE_PROFIT_PCT = 0.025        # 2.5% take profit (we expect bigger moves)
STOP_LOSS_PCT = 0.01          # 1% stop loss

# Alpaca Connection
print("Connecting to Alpaca...")
try:
    api = tradeapi.REST(API_KEY, SECRET_KEY, BASE_URL, api_version='v2')
    account = api.get_account()
    print(f"Connected. Paper account {account.id} is ready.")
except Exception as e:
    print(f"Failed to connect to Alpaca: {e}")
    print("Please check your API_KEY and SECRET_KEY.")
    exit()

# Helpers
# Check if market is open
def check_market_open(api):
    clock = api.get_clock()
    return clock.is_open

def get_strategy_signals(api, ticker):
    try:
        bars = api.get_bars(
            ticker, 
            "15Min", 
            limit=50,
            adjustment='raw'
        ).df
        
        if len(bars) < 50:
            return None

        # pandas_ta indicators
        bars.ta.bbands(length=20, append=True)
        bars.ta.kc(length=20, append=True)
        
        bars.rename(columns={
            "BBL_20_2.0": "BB_L", "BBU_20_2.0": "BB_U",
            "KCL_20_2.0": "KC_L", "KCU_20_2.0": "KC_U"
        }, inplace=True)
        
        # Squeeze defenitions
        is_squeeze_bottom = bars['BB_L'] > bars['KC_L']
        # Is the upper BB below the upper KC?
        is_squeeze_top = bars['BB_U'] < bars['KCU_20_2.0']
        # The SQUEEZE is ON if both are true
        bars['SQUEEZE_ON'] = is_squeeze_bottom & is_squeeze_top

        # Check the most recent completed bar
        last_bar = bars.iloc[-2] # -1 is the current, incomplete bar. -2 is the last closed one.
        
        # Trade signals check
        if last_bar['SQUEEZE_ON']:
            print(f"[{ticker}] Volatility Squeeze is ON.")
            # Squeeze was on check if breakout
            # Check if price just closed above the upper Bollinger Band
            if last_bar['close'] > last_bar['BB_U']:
                print(f"[{ticker}] SQUEEZE BREAKOUT DETECTED: BUY")
                return 'buy'
            # Check if price just closed below the lower Bollinger Band
            elif last_bar['close'] < last_bar['BB_L']:
                print(f"[{ticker}] SQUEEZE BREAKDOWN DETECTED: SELL")
                return 'sell'
        
        return None
            
    except Exception as e:
        print(f"[Error] Could not get signal for {ticker}: {e}")
        return None

def execute_trade(api, ticker, side):
    try:
        last_trade = api.get_latest_trade(ticker)
        current_price = last_trade.p
        
        qty = round(POSITION_SIZE_PER_TRADE / current_price)
        if qty == 0:
            print(f"[Trade] Position size too small for {ticker}. Skipping.")
            return

        if side == 'buy':
            take_profit_price = round(current_price * (1 + TAKE_PROFIT_PCT), 2)
            stop_loss_price = round(current_price * (1 - STOP_LOSS_PCT), 2)
        else: # 'sell'
            take_profit_price = round(current_price * (1 - TAKE_PROFIT_PCT), 2)
            stop_loss_price = round(current_price * (1 + STOP_LOSS_PCT), 2)

        print(f"[TRADE] Submitting {side} order for {qty} of {ticker}...")
        api.submit_order(
            symbol=ticker,
            qty=qty,
            side=side,
            type='market',
            time_in_force='day',
            order_class='bracket',
            take_profit={'limit_price': take_profit_price},
            stop_loss={'stop_price': stop_loss_price}
        )
        print(f"[TRADE] SUCCESS: {side} {ticker} @ {current_price}")
        print(f"    -> TP: {take_profit_price}, SL: {stop_loss_price}")

    except Exception as e:
        print(f"[Error] Trade execution failed for {ticker}: {e}")

# Main loop

def run_bot():
    traded_today = set()

    while True:
        try:
            # Check if market is open
            if not check_market_open(api):
                print("Market is closed. Sleeping...")
                traded_today = set() # Reset for the new day
                time.sleep(60 * 15) # Sleep 15 mins
                continue
            
            # Check if we are 15 mins from close
            clock = api.get_clock()
            if clock.minutes_until_close <= 15:
                print("Market closing soon. Liquidating all positions.")
                api.close_all_positions(cancel_orders=True)
                time.sleep(60 * 15) # Sleep until close
                continue

            # Main trading logic
            print(f"Checking for signals at {datetime.now()}")
            for ticker in TICKER_LIST:
                
                if ticker in traded_today:
                    continue 

                # Check for a signal
                signal = get_strategy_signals(api, ticker)
                
                if signal == 'buy':
                    print(f"[TRADE] Confirmed BUY signal for {ticker}.")
                    execute_trade(api, ticker, 'buy')
                    traded_today.add(ticker) # Don't trade again today
                    
                elif signal == 'sell':
                    print(f"[TRADE] Confirmed SELL signal for {ticker}.")
                    execute_trade(api, ticker, 'sell')
                    traded_today.add(ticker) # Don't trade again today

            # Wait 15 minutes for the next bar to close
            print("Sleeping for 15 minutes until next 15M bar...")
            time.sleep(60 * 15)

        except Exception as e:
            print(f"[Error] Main loop failed: {e}")
            time.sleep(30)

# Run bot
if __name__ == "__main__":
    print("Starting Alpaca Volatility Breakout Bot...")
    print("This bot does NOT use Ollama.")
    run_bot()