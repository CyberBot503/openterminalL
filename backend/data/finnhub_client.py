"""
Finnhub API Client — Free data source for OHLCV, options, news.

Free tier: 60 API calls/min, OHLCV up to 2 years.
Used when OpenBB is not configured.
"""
from __future__ import annotations

import time
import logging
from datetime import datetime, timedelta

import httpx

logger = logging.getLogger(__name__)

# Simple in-memory cache
_cache: dict[str, tuple[float, any]] = {}
_CACHE_TTL = 900  # 15 minutes


class FinnhubClient:
    """Async client for Finnhub API."""

    BASE_URL = "https://finnhub.io/api/v1"

    def __init__(self, api_key: str):
        self.api_key = api_key
        self._client = httpx.AsyncClient(timeout=15.0)

    async def _get(self, endpoint: str, params: dict | None = None) -> dict | list:
        cache_key = f"{endpoint}:{params}"
        now = time.time()

        if cache_key in _cache:
            ts, data = _cache[cache_key]
            if now - ts < _CACHE_TTL:
                return data

        if params is None:
            params = {}
        params["token"] = self.api_key

        try:
            resp = await self._client.get(f"{self.BASE_URL}{endpoint}", params=params)
            resp.raise_for_status()
            data = resp.json()
            _cache[cache_key] = (now, data)
            return data
        except httpx.HTTPError as e:
            logger.warning("Finnhub API error: %s", e)
            return {}

    async def get_candles(
        self,
        symbol: str,
        resolution: str = "D",
        days_back: int = 365,
    ) -> list[dict]:
        """Get OHLCV candle data."""
        now = int(datetime.now().timestamp())
        start = int((datetime.now() - timedelta(days=days_back)).timestamp())

        data = await self._get("/stock/candle", {
            "symbol": symbol,
            "resolution": resolution,
            "from": start,
            "to": now,
        })

        if not data or data.get("s") == "no_data":
            return []

        ohlcv = []
        timestamps = data.get("t", [])
        for i in range(len(timestamps)):
            ohlcv.append({
                "date": datetime.fromtimestamp(timestamps[i]).strftime("%Y-%m-%d"),
                "open": data["o"][i],
                "high": data["h"][i],
                "low": data["l"][i],
                "close": data["c"][i],
                "volume": data["v"][i],
            })

        return ohlcv

    async def get_quote(self, symbol: str) -> dict:
        """Get current quote."""
        data = await self._get("/quote", {"symbol": symbol})
        return {
            "current_price": data.get("c", 0),
            "change": data.get("d", 0),
            "change_percent": data.get("dp", 0),
            "high": data.get("h", 0),
            "low": data.get("l", 0),
            "open": data.get("o", 0),
            "previous_close": data.get("pc", 0),
        }

    async def get_company_news(
        self,
        symbol: str,
        days_back: int = 7,
    ) -> list[dict]:
        """Get company news articles."""
        end = datetime.now().strftime("%Y-%m-%d")
        start = (datetime.now() - timedelta(days=days_back)).strftime("%Y-%m-%d")

        data = await self._get("/company-news", {
            "symbol": symbol,
            "from": start,
            "to": end,
        })

        if not isinstance(data, list):
            return []

        articles = []
        for item in data[:20]:
            articles.append({
                "headline": item.get("headline", ""),
                "summary": item.get("summary", ""),
                "source": item.get("source", ""),
                "url": item.get("url", ""),
                "datetime": datetime.fromtimestamp(item.get("datetime", 0)).strftime("%Y-%m-%d %H:%M"),
                "sentiment": item.get("sentiment", 0),
            })

        return articles

    async def get_company_profile(self, symbol: str) -> dict:
        """Get company profile."""
        return await self._get("/stock/profile2", {"symbol": symbol})

    async def close(self):
        await self._client.aclose()
