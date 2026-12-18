"""
Multi-strategy, multi-timeframe signal engine for XAUUSD
"""
from typing import Dict, List, Optional, Tuple
import pandas as pd
import numpy as np
from config import (
    STRATEGY_WEIGHTS,
    MIN_SIGNAL_SCORE,
    ADX_TREND_THRESHOLD,
    DEFAULT_SL_ATR_MULT,
    DEFAULT_TP_ATR_MULT,
    MIN_RISK_REWARD,
    RSI_OVERBOUGHT,
    RSI_OVERSOLD,
)
from indicators import add_all_indicators, latest_values


class StrategySignal:
    def __init__(self, name: str, direction: int, strength: float, reason: str):
        """
        direction: 1 = BUY, -1 = SELL, 0 = NEUTRAL
        strength: 0.0 – 1.0
        """
        self.name = name
        self.direction = direction
        self.strength = max(0.0, min(1.0, strength))
        self.reason = reason

    def weighted_score(self) -> float:
        weight = STRATEGY_WEIGHTS.get(self.name, 1.0)
        return self.direction * self.strength * weight


def strategy_ema_cross(vals: dict) -> StrategySignal:
    ema_f = vals.get("ema_fast")
    ema_s = vals.get("ema_slow")
    prev_f = vals.get("prev_ema_fast")
    prev_s = vals.get("prev_ema_slow")
    close = vals.get("close")

    if None in (ema_f, ema_s, prev_f, prev_s, close):
        return StrategySignal("ema_cross", 0, 0.0, "Insufficient EMA data")

    # Fresh crossover
    if prev_f <= prev_s and ema_f > ema_s:
        return StrategySignal(
            "ema_cross", 1, 0.9, f"Bullish EMA {9}/{21} crossover"
        )
    if prev_f >= prev_s and ema_f < ema_s:
        return StrategySignal(
            "ema_cross", -1, 0.9, f"Bearish EMA {9}/{21} crossover"
        )

    # Trend bias
    if ema_f > ema_s and close > ema_f:
        strength = min(1.0, (ema_f - ema_s) / ema_s * 50)
        return StrategySignal("ema_cross", 1, 0.4 + strength * 0.3, "Price above rising fast EMA")
    if ema_f < ema_s and close < ema_f:
        strength = min(1.0, (ema_s - ema_f) / ema_s * 50)
        return StrategySignal("ema_cross", -1, 0.4 + strength * 0.3, "Price below falling fast EMA")

    return StrategySignal("ema_cross", 0, 0.2, "EMAs mixed / no clear bias")


def strategy_rsi(vals: dict) -> StrategySignal:
    rsi = vals.get("rsi")
    if rsi is None:
        return StrategySignal("rsi", 0, 0.0, "No RSI")

    if rsi <= RSI_OVERSOLD:
        strength = (RSI_OVERSOLD - rsi) / RSI_OVERSOLD
        return StrategySignal("rsi", 1, 0.6 + strength * 0.4, f"RSI oversold ({rsi:.1f})")
    if rsi >= RSI_OVERBOUGHT:
        strength = (rsi - RSI_OVERBOUGHT) / (100 - RSI_OVERBOUGHT)
        return StrategySignal("rsi", -1, 0.6 + strength * 0.4, f"RSI overbought ({rsi:.1f})")

    # Momentum bias around 50
    if rsi > 55:
        return StrategySignal("rsi", 1, 0.35, f"RSI bullish momentum ({rsi:.1f})")
    if rsi < 45:
        return StrategySignal("rsi", -1, 0.35, f"RSI bearish momentum ({rsi:.1f})")

    return StrategySignal("rsi", 0, 0.2, f"RSI neutral ({rsi:.1f})")


def strategy_macd(vals: dict) -> StrategySignal:
    hist = vals.get("macd_hist")
    prev_hist = vals.get("prev_macd_hist")
    macd = vals.get("macd")
    signal = vals.get("macd_signal")

    if hist is None or macd is None or signal is None:
        return StrategySignal("macd", 0, 0.0, "No MACD data")

    # Histogram cross
    if prev_hist is not None:
        if prev_hist <= 0 < hist:
            return StrategySignal("macd", 1, 0.85, "MACD histogram turned positive")
        if prev_hist >= 0 > hist:
            return StrategySignal("macd", -1, 0.85, "MACD histogram turned negative")

    if hist > 0 and macd > signal:
        return StrategySignal("macd", 1, 0.5, "MACD above signal (bullish)")
    if hist < 0 and macd < signal:
        return StrategySignal("macd", -1, 0.5, "MACD below signal (bearish)")

    return StrategySignal("macd", 0, 0.2, "MACD mixed")


def strategy_bollinger(vals: dict) -> StrategySignal:
    close = vals.get("close")
    upper = vals.get("bb_upper")
    lower = vals.get("bb_lower")
    mid = vals.get("bb_mid")

    if None in (close, upper, lower, mid):
        return StrategySignal("bollinger", 0, 0.0, "No Bollinger data")

    width = (upper - lower) / mid if mid else 0

    if close <= lower:
        return StrategySignal(
            "bollinger", 1, 0.75, f"Price at/below lower Bollinger Band (squeeze potential)"
        )
    if close >= upper:
        return StrategySignal(
            "bollinger", -1, 0.75, f"Price at/above upper Bollinger Band"
        )

    # Mean reversion mild bias
    if close < mid:
        return StrategySignal("bollinger", 1, 0.3, "Price below BB midline")
    if close > mid:
        return StrategySignal("bollinger", -1, 0.3, "Price above BB midline")

    return StrategySignal("bollinger", 0, 0.15, "Price near BB middle")


def strategy_stoch(vals: dict) -> StrategySignal:
    k = vals.get("stoch_k")
    d = vals.get("stoch_d")
    if k is None or d is None:
        return StrategySignal("stoch", 0, 0.0, "No Stochastic")

    if k < 20 and d < 20:
        return StrategySignal("stoch", 1, 0.7, f"Stochastic oversold (K={k:.1f})")
    if k > 80 and d > 80:
        return StrategySignal("stoch", -1, 0.7, f"Stochastic overbought (K={k:.1f})")

    if k > d and k > 50:
        return StrategySignal("stoch", 1, 0.4, "Stochastic bullish cross / rising")
    if k < d and k < 50:
        return StrategySignal("stoch", -1, 0.4, "Stochastic bearish cross / falling")

    return StrategySignal("stoch", 0, 0.2, "Stochastic neutral")


def strategy_adx_trend(vals: dict) -> StrategySignal:
    adx = vals.get("adx")
    di_p = vals.get("di_plus")
    di_m = vals.get("di_minus")
    super_dir = vals.get("supertrend_dir")

    if adx is None:
        return StrategySignal("adx_trend", 0, 0.0, "No ADX")

    is_trending = adx >= ADX_TREND_THRESHOLD

    if not is_trending:
        return StrategySignal(
            "adx_trend", 0, 0.3, f"ADX {adx:.1f} < {ADX_TREND_THRESHOLD} → ranging market"
        )

    # Strong trend
    if di_p is not None and di_m is not None:
        if di_p > di_m:
            strength = min(1.0, (adx - ADX_TREND_THRESHOLD) / 30 + 0.5)
            reason = f"Strong uptrend (ADX {adx:.1f}, +DI > -DI)"
            if super_dir == 1:
                strength = min(1.0, strength + 0.15)
                reason += " + Supertrend bullish"
            return StrategySignal("adx_trend", 1, strength, reason)
        else:
            strength = min(1.0, (adx - ADX_TREND_THRESHOLD) / 30 + 0.5)
            reason = f"Strong downtrend (ADX {adx:.1f}, -DI > +DI)"
            if super_dir == -1:
                strength = min(1.0, strength + 0.15)
                reason += " + Supertrend bearish"
            return StrategySignal("adx_trend", -1, strength, reason)

    return StrategySignal("adx_trend", 0, 0.4, f"ADX {adx:.1f} trending but DI unclear")


def strategy_price_action(vals: dict) -> StrategySignal:
    """Simple candle bias + higher timeframe EMA context."""
    close = vals.get("close")
    open_ = vals.get("open")
    high = vals.get("high")
    low = vals.get("low")
    ema50 = vals.get("ema_50")
    ema200 = vals.get("ema_200")

    if None in (close, open_, high, low):
        return StrategySignal("price_action", 0, 0.0, "No OHLC")

    body = close - open_
    range_ = high - low if high != low else 1e-9
    body_ratio = abs(body) / range_

    direction = 1 if body > 0 else -1 if body < 0 else 0
    strength = min(0.6, body_ratio)

    # Higher timeframe bias
    bias = 0
    if ema50 and ema200:
        if close > ema50 > ema200:
            bias = 1
        elif close < ema50 < ema200:
            bias = -1

    if bias != 0 and direction == bias:
        strength = min(1.0, strength + 0.3)
        return StrategySignal(
            "price_action",
            direction,
            strength,
            "Strong candle in direction of higher TF trend",
        )
    if bias != 0 and direction != 0 and direction != bias:
        return StrategySignal(
            "price_action",
            bias,
            0.25,
            "Counter-trend candle — higher TF bias preferred",
        )

    return StrategySignal("price_action", direction, strength, "Candle body bias")


ALL_STRATEGIES = [
    strategy_ema_cross,
    strategy_rsi,
    strategy_macd,
    strategy_bollinger,
    strategy_stoch,
    strategy_adx_trend,
    strategy_price_action,
]


def analyze_timeframe(df: pd.DataFrame, tf_label: str) -> dict:
    """Run all strategies on one timeframe and return a summary."""
    if df.empty or len(df) < 30:
        return {
            "tf": tf_label,
            "valid": False,
            "score": 0.0,
            "direction": 0,
            "signals": [],
            "vals": {},
            "message": "Not enough data",
        }

    df_ind = add_all_indicators(df)
    vals = latest_values(df_ind)

    signals: List[StrategySignal] = []
    for strat in ALL_STRATEGIES:
        try:
            signals.append(strat(vals))
        except Exception as e:
            signals.append(StrategySignal(strat.__name__, 0, 0.0, f"Error: {e}"))

    total_score = sum(s.weighted_score() for s in signals)
    # Normalize roughly by number of strategies
    direction = 1 if total_score > 0.5 else -1 if total_score < -0.5 else 0

    return {
        "tf": tf_label,
        "valid": True,
        "score": round(total_score, 3),
        "direction": direction,
        "signals": signals,
        "vals": vals,
        "message": "OK",
    }


def calculate_tp_sl(
    direction: int,
    entry: float,
    atr: Optional[float],
    sl_mult: float = DEFAULT_SL_ATR_MULT,
    tp_mult: float = DEFAULT_TP_ATR_MULT,
) -> dict:
    """Compute Stop Loss and Take Profit based on ATR."""
    if atr is None or atr <= 0 or entry is None:
        # Fallback fixed distance (gold typically moves $5–15 intraday)
        atr = 8.0

    if direction == 1:  # BUY
        sl = entry - atr * sl_mult
        tp = entry + atr * tp_mult
    elif direction == -1:  # SELL
        sl = entry + atr * sl_mult
        tp = entry - atr * tp_mult
    else:
        return {
            "entry": entry,
            "sl": None,
            "tp": None,
            "risk": None,
            "reward": None,
            "rr": None,
            "atr": atr,
        }

    risk = abs(entry - sl)
    reward = abs(tp - entry)
    rr = reward / risk if risk > 0 else 0

    return {
        "entry": round(entry, 2),
        "sl": round(sl, 2),
        "tp": round(tp, 2),
        "risk": round(risk, 2),
        "reward": round(reward, 2),
        "rr": round(rr, 2),
        "atr": round(atr, 2),
        "sl_mult": sl_mult,
        "tp_mult": tp_mult,
    }


def generate_overall_signal(
    tf_results: Dict[str, dict],
    primary_tf: str = "M15",
) -> dict:
    """
    Combine multi-timeframe analysis into one actionable signal.
    Higher timeframes have more weight for bias.
    """
    # Weights for timeframes (higher TF = stronger bias)
    tf_weights = {
        "D1": 2.0,
        "H4": 1.7,
        "H1": 1.4,
        "M30": 1.1,
        "M15": 1.0,
        "M5": 0.7,
        "M1": 0.4,
    }

    weighted_score = 0.0
    total_weight = 0.0
    details = []
    ranging_count = 0
    valid_count = 0

    for tf, res in tf_results.items():
        if not res.get("valid"):
            continue
        valid_count += 1
        w = tf_weights.get(tf, 1.0)
        score = res["score"]
        weighted_score += score * w
        total_weight += w

        # Check if ADX says ranging
        adx_sig = next((s for s in res["signals"] if s.name == "adx_trend"), None)
        if adx_sig and adx_sig.direction == 0 and "ranging" in adx_sig.reason.lower():
            ranging_count += 1

        details.append(
            {
                "tf": tf,
                "score": res["score"],
                "direction": res["direction"],
                "weight": w,
            }
        )

    if total_weight == 0 or valid_count == 0:
        return {
            "action": "NO TRADE",
            "confidence": 0.0,
            "direction": 0,
            "reason": "No valid timeframe data",
            "details": details,
            "tp_sl": None,
            "is_worth_trading": False,
        }

    final_score = weighted_score / total_weight

    # Direction & confidence
    if final_score >= MIN_SIGNAL_SCORE / 5:  # scaled
        direction = 1
        action = "BUY"
    elif final_score <= -MIN_SIGNAL_SCORE / 5:
        direction = -1
        action = "SELL"
    else:
        direction = 0
        action = "NO TRADE"

    confidence = min(100.0, abs(final_score) * 25)

    # Is it worth trading?
    is_worth = True
    reasons = []

    if ranging_count >= valid_count * 0.6:
        is_worth = False
        reasons.append("Majority of timeframes show ranging market (low ADX)")
        action = "NO TRADE"
        direction = 0

    if abs(final_score) < 0.8:
        is_worth = False
        reasons.append("Weak multi-timeframe consensus")
        action = "NO TRADE"
        direction = 0

    # Primary TF values for entry / ATR
    primary = tf_results.get(primary_tf) or next(
        (r for r in tf_results.values() if r.get("valid")), None
    )
    entry = None
    atr = None
    if primary and primary.get("vals"):
        entry = primary["vals"].get("close")
        atr = primary["vals"].get("atr")

    tp_sl = None
    if direction != 0 and entry is not None:
        tp_sl = calculate_tp_sl(direction, entry, atr)
        if tp_sl["rr"] is not None and tp_sl["rr"] < MIN_RISK_REWARD:
            is_worth = False
            reasons.append(f"Risk:Reward {tp_sl['rr']} below minimum {MIN_RISK_REWARD}")

    if not is_worth and action != "NO TRADE":
        action = "NO TRADE"
        direction = 0

    reason_text = (
        f"Multi-TF score {final_score:.2f}. "
        + ("; ".join(reasons) if reasons else "Aligned signals across timeframes.")
    )

    return {
        "action": action,
        "confidence": round(confidence, 1),
        "direction": direction,
        "final_score": round(final_score, 3),
        "reason": reason_text,
        "details": details,
        "tp_sl": tp_sl,
        "is_worth_trading": is_worth and action != "NO TRADE",
        "ranging_ratio": ranging_count / valid_count if valid_count else 0,
        "primary_tf": primary_tf,
        "entry_price": entry,
    }
