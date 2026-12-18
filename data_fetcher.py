"""
Fetch OHLCV data for XAU/USD from Twelve Data API
"""
import time
from typing import Dict, Optional
import pandas as pd
import requests
from config import TWELVEDATA_API_KEY, SYMBOL, OUTPUT_SIZES


class TwelveDataFetcher:
    BASE_URL = "https://api.twelvedata.com"

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or TWELVEDATA_API_KEY
        if not self.api_key:
            raise ValueError(
                "Twelve Data API key is required. "
                "Set TWELVEDATA_API_KEY in .env or pass it to the constructor."
            )

    def _request(self, endpoint: str, params: dict) -> dict:
        params = {**params, "apikey": self.api_key}
        url = f"{self.BASE_URL}/{endpoint}"
        resp = requests.get(url, params=params, timeout=30)
        data = resp.json()

        if "code" in data and data["code"] != 200:
            # Twelve Data uses status or code for errors
            msg = data.get("message", str(data))
            raise RuntimeError(f"Twelve Data API error: {msg}")

        if data.get("status") == "error":
            raise RuntimeError(f"Twelve Data API error: {data.get('message', data)}")

        return data

    def get_time_series(
        self,
        interval: str,
        outputsize: Optional[int] = None,
        timezone: str = "UTC",
    ) -> pd.DataFrame:
        """
        Fetch OHLCV time series.
        interval: '1min', '5min', '15min', '30min', '1h', '4h', '1day', ...
        """
        size = outputsize or OUTPUT_SIZES.get(interval, 100)
        data = self._request(
            "time_series",
            {
                "symbol": SYMBOL,
                "interval": interval,
                "outputsize": size,
                "timezone": timezone,
                "order": "ASC",  # oldest first
            },
        )

        if "values" not in data:
            raise RuntimeError(f"No values returned for {SYMBOL} {interval}: {data}")

        df = pd.DataFrame(data["values"])
        df["datetime"] = pd.to_datetime(df["datetime"])
        df = df.set_index("datetime")
        for col in ["open", "high", "low", "close"]:
            df[col] = pd.to_numeric(df[col], errors="coerce")
        if "volume" in df.columns:
            df["volume"] = pd.to_numeric(df["volume"], errors="coerce").fillna(0)
        else:
            df["volume"] = 0.0

        df = df.sort_index()
        return df[["open", "high", "low", "close", "volume"]]

    def get_quote(self) -> dict:
        """Latest quote for XAU/USD"""
        data = self._request("quote", {"symbol": SYMBOL})
        return data

    def get_multi_timeframe(
        self, intervals: Dict[str, str], sleep_between: float = 0.35
    ) -> Dict[str, pd.DataFrame]:
        """
        Fetch multiple timeframes.
        intervals: mapping label -> interval string, e.g. {"M15": "15min"}
        Free plan has rate limits; we sleep a bit between calls.
        """
        result = {}
        for label, interval in intervals.items():
            try:
                df = self.get_time_series(interval)
                result[label] = df
            except Exception as e:
                print(f"Failed to fetch {label} ({interval}): {e}")
                result[label] = pd.DataFrame()
            time.sleep(sleep_between)
        return result
