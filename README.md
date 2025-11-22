# Volatility Breakout Algorithm:

1. Strategy Concept

This bot trades an "intraday volatility breakout" strategy, also known as a "squeeze."

The main idea is that stock prices move between quiet, low-volatility periods (when the price chops sideways) and loud, high-volatility periods (when the price makes a big move up or down). This strategy is designed to find stocks that are currently "quiet" and then place a trade the moment they "break out" into a "loud" move.

2. How It Works

Find the "Squeeze": The bot uses 15-minute price bars and calculates two indicators: Bollinger Bands and Keltner Channels. A "squeeze" (the "quiet" period) is detected when the Bollinger Bands move inside the Keltner Channels.

Find the "Breakout": While a stock is in a "squeeze," the bot watches for the price to close outside the Bollinger Bands.

Trade Signals:

BUY Signal: The squeeze is on AND the price closes above the upper Bollinger Band.

SELL (SHORT) Signal: The squeeze is on AND the price closes below the lower Bollinger Band.

This strategy only uses the Alpaca API for price data and a library called pandas_ta for the indicators. It does not use any LLMs or news.

3. How to Run

Prerequisites:

Python 3

Required Libraries: You must install these first.

```
pip install alpaca-trade-api pandas pandas_ta
```

(Note: pandas_ta is a new library needed for this strategy).

Setup:

Edit the Python File: Open the .py script and change the two variables at the top:

```
API_KEY = "YOUR_NEW_KEY"

SECRET_KEY = "YOUR_NEW_SECRET"
```

Execution:

Run the script from your terminal:

```
python squeeze_Model.py
```

(e.g., python breakout_bot.py)

4. Bot Behavior

When you run it, the bot will connect to Alpaca and wait for the market to open.

The strategy runs on 15-minute bars, so the bot will check for signals, then "sleep" for 15 minutes before checking again.

When a trade is placed, it's a full "bracket order," which means it automatically includes a Take Profit and a Stop Loss.

The bot will automatically sell any open positions 15 minutes before the market closes.

You can just leave it running, and it will handle everything on its own.