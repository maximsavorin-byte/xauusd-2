"""
Technical indicators for XAUUSD analysis
"""
import pandas as pd
import numpy as np
import pandas_ta as ta
from config import (
    RSI_PERIOD,
    EMA_FAST,
    EMA_SLOW,
    EMA_TREND,
    EMA_LONG,
    MACD_FAST,
    MACD_SLOW,
    MACD_SIGNAL,
    BB_PERIOD,
    BB_STD,
    STOCH_K,
    STOCH_D,
    STOCH_SMOOTH,
    ATR_PERIOD,
    ADX_PERIOD,
)


def add_all_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Add a full suite of indicators used by the signal engine."""
    if df.empty or len(df) < 50:
        return df

    out = df.copy()

    # EMAs
    out["ema_fast"] = ta.ema(out["close"], length=EMA_FAST)
    out["ema_slow"] = ta.ema(out["close"], length=EMA_SLOW)
    out["ema_50"] = ta.ema(out["close"], length=EMA_TREND)
    out["ema_200"] = ta.ema(out["close"], length=EMA_LONG)

    # RSI
    out["rsi"] = ta.rsi(out["close"], length=RSI_PERIOD)

    # MACD
    macd = ta.macd(
        out["close"],
        fast=MACD_FAST,
        slow=MACD_SLOW,
        signal=MACD_SIGNAL,
    )
    if macd is not None and not macd.empty:
        out = out.join(macd)

    # Bollinger Bands
    bb = ta.bbands(out["close"], length=BB_PERIOD, std=BB_STD)
    if bb is not None and not bb.empty:
        out = out.join(bb)

    # Stochastic
    stoch = ta.stoch(
        out["high"],
        out["low"],
        out["close"],
        k=STOCH_K,
        d=STOCH_D,
        smooth_k=STOCH_SMOOTH,
    )
    if stoch is not None and not stoch.empty:
        out = out.join(stoch)

    # ATR
    out["atr"] = ta.atr(out["high"], out["low"], out["close"], length=ATR_PERIOD)

    # ADX
    adx = ta.adx(out["high"], out["low"], out["close"], length=ADX_PERIOD)
    if adx is not None and not adx.empty:
        out = out.join(adx)

    # Supertrend (nice for gold)
    st = ta.supertrend(out["high"], out["low"], out["close"], length=10, multiplier=3.0)
    if st is not None and not st.empty:
        out = out.join(st)

    return out


def _find_col(df: pd.DataFrame, prefix: str):
    """Find first column that starts with prefix (handles slight name variations)."""
    for c in df.columns:
        if str(c).startswith(prefix):
            return c
    return None


def latest_values(df: pd.DataFrame) -> dict:
    """Return the most recent row as a clean dict of key indicators."""
    if df.empty:
        return {}
    row = df.iloc[-1]
    prev = df.iloc[-2] if len(df) > 1 else row

    def safe(v, default=None):
        if v is None or (isinstance(v, float) and pd.isna(v)):
            return default
        try:
            return float(v)
        except (TypeError, ValueError):
            return default

    # Flexible column lookup for pandas_ta naming
    macd_col = _find_col(df, "MACD_") or "MACD_12_26_9"
    macds_col = _find_col(df, "MACDs_") or "MACDs_12_26_9"
    macdh_col = _find_col(df, "MACDh_") or "MACDh_12_26_9"
    bbu_col = _find_col(df, "BBU_")
    bbm_col = _find_col(df, "BBM_")
    bbl_col = _find_col(df, "BBL_")
    stochk_col = _find_col(df, "STOCHk_")
    stochd_col = _find_col(df, "STOCHd_")
    adx_col = _find_col(df, "ADX_")
    dmp_col = _find_col(df, "DMP_")
    dmn_col = _find_col(df, "DMN_")
    super_col = _find_col(df, "SUPERT_")
    superd_col = _find_col(df, "SUPERTd_")

    return {
        "close": safe(row["close"]),
        "open": safe(row["open"]),
        "high": safe(row["high"]),
        "low": safe(row["low"]),
        "ema_fast": safe(row.get("ema_fast")),
        "ema_slow": safe(row.get("ema_slow")),
        "ema_50": safe(row.get("ema_50")),
        "ema_200": safe(row.get("ema_200")),
        "rsi": safe(row.get("rsi")),
        "macd": safe(row.get(macd_col)),
        "macd_signal": safe(row.get(macds_col)),
        "macd_hist": safe(row.get(macdh_col)),
        "bb_upper": safe(row.get(bbu_col)) if bbu_col else None,
        "bb_mid": safe(row.get(bbm_col)) if bbm_col else None,
        "bb_lower": safe(row.get(bbl_col)) if bbl_col else None,
        "stoch_k": safe(row.get(stochk_col)) if stochk_col else None,
        "stoch_d": safe(row.get(stochd_col)) if stochd_col else None,
        "atr": safe(row.get("atr")),
        "adx": safe(row.get(adx_col)) if adx_col else None,
        "di_plus": safe(row.get(dmp_col)) if dmp_col else None,
        "di_minus": safe(row.get(dmn_col)) if dmn_col else None,
        "supertrend": safe(row.get(super_col)) if super_col else None,
        "supertrend_dir": safe(row.get(superd_col)) if superd_col else None,
        "prev_close": safe(prev["close"]),
        "prev_ema_fast": safe(prev.get("ema_fast")),
        "prev_ema_slow": safe(prev.get("ema_slow")),
        "prev_macd_hist": safe(prev.get(macdh_col)),
    }
