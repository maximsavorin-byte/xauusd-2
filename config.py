"""
Configuration for XAUUSD Signal Engine
"""
import os
from dotenv import load_dotenv

load_dotenv()

# API
TWELVEDATA_API_KEY = os.getenv("TWELVEDATA_API_KEY", "")
SYMBOL = "XAU/USD"

# Timeframes to analyze (Twelve Data intervals)
TIMEFRAMES = {
    "M1": "1min",
    "M5": "5min",
    "M15": "15min",
    "M30": "30min",
    "H1": "1h",
    "H4": "4h",
    "D1": "1day",
}

# How many candles to fetch per timeframe
OUTPUT_SIZES = {
    "1min": 200,
    "5min": 200,
    "15min": 200,
    "30min": 200,
    "1h": 200,
    "4h": 150,
    "1day": 100,
}

# Indicator parameters tuned for Gold
RSI_PERIOD = 14
RSI_OVERBOUGHT = 70
RSI_OVERSOLD = 30

EMA_FAST = 9
EMA_SLOW = 21
EMA_TREND = 50
EMA_LONG = 200

MACD_FAST = 12
MACD_SLOW = 26
MACD_SIGNAL = 9

BB_PERIOD = 20
BB_STD = 2.0

STOCH_K = 14
STOCH_D = 3
STOCH_SMOOTH = 3

ATR_PERIOD = 14
ADX_PERIOD = 14
ADX_TREND_THRESHOLD = 25  # Below this = ranging, avoid strong directional trades

# Risk management defaults
DEFAULT_SL_ATR_MULT = 1.5
DEFAULT_TP_ATR_MULT = 3.0  # 1:2 Risk:Reward
MIN_RISK_REWARD = 1.5

# Signal scoring weights
STRATEGY_WEIGHTS = {
    "ema_cross": 1.2,
    "rsi": 1.0,
    "macd": 1.1,
    "bollinger": 1.0,
    "stoch": 0.9,
    "adx_trend": 1.3,
    "price_action": 1.0,
}

# Minimum consensus score to issue a signal (out of weighted max)
MIN_SIGNAL_SCORE = 3.5
