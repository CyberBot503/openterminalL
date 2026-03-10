"""Three-Tier Confluence Analysis (LONG / MEDIUM / SHORT).

Computes three independent trend tiers and an agreement score to identify
confluence-based trading signals from price and volume data.

Ultra-tier analytics module for OpenTerminal.
"""

from __future__ import annotations

from typing import Optional

import numpy as np


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _sma(arr: np.ndarray, period: int) -> np.ndarray:
    """Simple moving average.  Returns array of same length with NaN fill."""
    if len(arr) < period:
        return np.full_like(arr, np.nan, dtype=np.float64)
    cumsum = np.cumsum(arr, dtype=np.float64)
    cumsum[period:] = cumsum[period:] - cumsum[:-period]
    result = np.full_like(arr, np.nan, dtype=np.float64)
    result[period - 1 :] = cumsum[period - 1 :] / period
    return result


def _ema(arr: np.ndarray, period: int) -> np.ndarray:
    """Exponential moving average."""
    result = np.full_like(arr, np.nan, dtype=np.float64)
    if len(arr) < period:
        return result
    k = 2.0 / (period + 1)
    # Seed with SMA of first *period* values
    result[period - 1] = np.mean(arr[:period])
    for i in range(period, len(arr)):
        result[i] = arr[i] * k + result[i - 1] * (1.0 - k)
    return result


def _rsi(closes: np.ndarray, period: int = 14) -> np.ndarray:
    """Relative Strength Index (Wilder smoothing)."""
    result = np.full(len(closes), np.nan, dtype=np.float64)
    if len(closes) < period + 1:
        return result
    deltas = np.diff(closes)
    gains = np.where(deltas > 0, deltas, 0.0)
    losses = np.where(deltas < 0, -deltas, 0.0)

    avg_gain = np.mean(gains[:period])
    avg_loss = np.mean(losses[:period])

    # First RSI value
    if avg_loss == 0:
        result[period] = 100.0
    else:
        result[period] = 100.0 - 100.0 / (1.0 + avg_gain / avg_loss)

    for i in range(period, len(deltas)):
        avg_gain = (avg_gain * (period - 1) + gains[i]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i]) / period
        if avg_loss == 0:
            result[i + 1] = 100.0
        else:
            rs = avg_gain / avg_loss
            result[i + 1] = 100.0 - 100.0 / (1.0 + rs)

    return result


def _stochastic(
    highs: np.ndarray,
    lows: np.ndarray,
    closes: np.ndarray,
    k_period: int = 14,
    d_period: int = 3,
    smooth_k: int = 3,
) -> tuple[np.ndarray, np.ndarray]:
    """Stochastic oscillator (%K, %D).

    Returns smoothed %K and %D (SMA of smoothed %K).
    """
    n = len(closes)
    raw_k = np.full(n, np.nan, dtype=np.float64)

    for i in range(k_period - 1, n):
        h = np.max(highs[i - k_period + 1 : i + 1])
        lo = np.min(lows[i - k_period + 1 : i + 1])
        if h == lo:
            raw_k[i] = 50.0  # flat range
        else:
            raw_k[i] = 100.0 * (closes[i] - lo) / (h - lo)

    # Smooth %K
    smooth_k_arr = _sma(raw_k, smooth_k)
    # %D is SMA of smoothed %K
    d_arr = _sma(smooth_k_arr, d_period)

    return smooth_k_arr, d_arr


def _macd(
    closes: np.ndarray,
    fast: int = 12,
    slow: int = 26,
    signal: int = 9,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """MACD line, signal line, histogram."""
    ema_fast = _ema(closes, fast)
    ema_slow = _ema(closes, slow)
    macd_line = ema_fast - ema_slow
    signal_line = _ema(macd_line, signal)
    histogram = macd_line - signal_line
    return macd_line, signal_line, histogram


def _safe_last(arr: np.ndarray) -> float:
    """Return last non-NaN value, or NaN."""
    valid = arr[~np.isnan(arr)]
    if len(valid) == 0:
        return float("nan")
    return float(valid[-1])


def _round_or_none(value: float, decimals: int = 6) -> float | None:
    """Round a value, returning None if NaN."""
    if value is None or np.isnan(value):
        return None
    return round(value, decimals)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def compute_confluence(
    closes: np.ndarray | list[float],
    highs: Optional[np.ndarray | list[float]] = None,
    lows: Optional[np.ndarray | list[float]] = None,
    volumes: Optional[np.ndarray | list[float]] = None,
) -> dict:
    """Compute three-tier confluence analysis.

    Parameters
    ----------
    closes : array-like
        Closing prices (oldest first).
    highs : array-like, optional
        High prices.  Defaults to *closes* if not provided.
    lows : array-like, optional
        Low prices.  Defaults to *closes* if not provided.
    volumes : array-like, optional
        Volume data (unused in current implementation but reserved).

    Returns
    -------
    dict
        Confluence analysis results.  See module docstring for full schema.
    """
    closes = np.asarray(closes, dtype=np.float64)
    n = len(closes)

    if n == 0:
        return _empty_result()

    # Remove any leading NaN values
    first_valid = 0
    for i in range(n):
        if not np.isnan(closes[i]):
            first_valid = i
            break
    else:
        return _empty_result()

    closes = closes[first_valid:]
    n = len(closes)

    highs = np.asarray(highs, dtype=np.float64)[first_valid:] if highs is not None else closes.copy()
    lows = np.asarray(lows, dtype=np.float64)[first_valid:] if lows is not None else closes.copy()

    # Ensure arrays are the same length
    min_len = min(len(closes), len(highs), len(lows))
    closes = closes[:min_len]
    highs = highs[:min_len]
    lows = lows[:min_len]
    n = min_len

    if n == 0:
        return _empty_result()

    # ------------------------------------------------------------------
    # Compute all indicators
    # ------------------------------------------------------------------
    sma5 = _sma(closes, 5)
    sma20 = _sma(closes, 20)
    sma50 = _sma(closes, 50)
    sma200 = _sma(closes, 200)

    rsi_arr = _rsi(closes, 14)
    stoch_k, stoch_d = _stochastic(highs, lows, closes, 14, 3, 3)
    macd_line, macd_signal, macd_hist = _macd(closes, 12, 26, 9)

    # ------------------------------------------------------------------
    # LONG tier (50-200 day) — needs >= 200 data points
    # ------------------------------------------------------------------
    long_available = n >= 200
    if long_available:
        cur_sma50 = _safe_last(sma50)
        cur_sma200 = _safe_last(sma200)

        # 200-day SMA slope over last 20 days
        sma200_recent = sma200[-20:]
        valid_slope = sma200_recent[~np.isnan(sma200_recent)]
        if len(valid_slope) >= 2:
            slope_200d = float(valid_slope[-1] - valid_slope[0]) / len(valid_slope)
        else:
            slope_200d = 0.0

        long_bullish = 0
        long_bearish = 0

        if not (np.isnan(cur_sma50) or np.isnan(cur_sma200)):
            if cur_sma50 > cur_sma200:
                long_bullish += 1  # golden cross territory
            elif cur_sma50 < cur_sma200:
                long_bearish += 1  # death cross territory

        if slope_200d > 0:
            long_bullish += 1
        elif slope_200d < 0:
            long_bearish += 1

        if long_bullish > long_bearish:
            long_dir = "Bullish"
        elif long_bearish > long_bullish:
            long_dir = "Bearish"
        else:
            long_dir = "Neutral"

        long_trend = {
            "direction": long_dir,
            "sma50": round(cur_sma50, 6),
            "sma200": round(cur_sma200, 6),
            "slope_200d": round(slope_200d, 6),
        }
    else:
        long_trend = {
            "direction": "Neutral",
            "sma50": _round_or_none(_safe_last(sma50)) if n >= 50 else None,
            "sma200": None,
            "slope_200d": None,
        }

    # ------------------------------------------------------------------
    # MEDIUM tier (20-50 day) — needs >= 50 data points
    # ------------------------------------------------------------------
    medium_available = n >= 50
    if medium_available:
        cur_sma20 = _safe_last(sma20)
        cur_sma50_m = _safe_last(sma50)
        cur_macd = _safe_last(macd_line)
        cur_macd_signal = _safe_last(macd_signal)
        cur_macd_hist = _safe_last(macd_hist)

        med_bullish = 0
        med_bearish = 0

        # SMA20 vs SMA50 cross
        if not (np.isnan(cur_sma20) or np.isnan(cur_sma50_m)):
            if cur_sma20 > cur_sma50_m:
                med_bullish += 1
            elif cur_sma20 < cur_sma50_m:
                med_bearish += 1

        # MACD signal line cross
        if not (np.isnan(cur_macd) or np.isnan(cur_macd_signal)):
            if cur_macd > cur_macd_signal:
                med_bullish += 1
            elif cur_macd < cur_macd_signal:
                med_bearish += 1

        # MACD histogram direction
        if not np.isnan(cur_macd_hist):
            if cur_macd_hist > 0:
                med_bullish += 1
            elif cur_macd_hist < 0:
                med_bearish += 1

        if med_bullish > med_bearish:
            med_dir = "Bullish"
        elif med_bearish > med_bullish:
            med_dir = "Bearish"
        else:
            med_dir = "Neutral"

        medium_trend = {
            "direction": med_dir,
            "sma20": round(cur_sma20, 6),
            "sma50": round(cur_sma50_m, 6),
            "macd": _round_or_none(cur_macd),
            "macd_signal": _round_or_none(cur_macd_signal),
            "macd_histogram": _round_or_none(cur_macd_hist),
        }
    else:
        medium_trend = {
            "direction": "Neutral",
            "sma20": _round_or_none(_safe_last(sma20)) if n >= 20 else None,
            "sma50": None,
            "macd": None,
            "macd_signal": None,
            "macd_histogram": None,
        }

    # ------------------------------------------------------------------
    # SHORT tier (5-20 day) — needs >= 20 data points
    # ------------------------------------------------------------------
    short_available = n >= 20
    if short_available:
        cur_sma5 = _safe_last(sma5)
        cur_sma20_s = _safe_last(sma20)
        cur_rsi = _safe_last(rsi_arr)
        cur_stoch_k = _safe_last(stoch_k)
        cur_stoch_d = _safe_last(stoch_d)

        short_bullish = 0
        short_bearish = 0

        # SMA5 vs SMA20
        if not (np.isnan(cur_sma5) or np.isnan(cur_sma20_s)):
            if cur_sma5 > cur_sma20_s:
                short_bullish += 1
            elif cur_sma5 < cur_sma20_s:
                short_bearish += 1

        # RSI
        if not np.isnan(cur_rsi):
            if cur_rsi > 60:
                short_bullish += 1
            elif cur_rsi < 40:
                short_bearish += 1

        # Stochastic — momentum reading
        if not np.isnan(cur_stoch_k):
            if cur_stoch_k > 80:
                short_bullish += 1
            elif cur_stoch_k < 20:
                short_bearish += 1

        if short_bullish > short_bearish:
            short_dir = "Bullish"
        elif short_bearish > short_bullish:
            short_dir = "Bearish"
        else:
            short_dir = "Neutral"

        short_trend = {
            "direction": short_dir,
            "sma5": round(cur_sma5, 6),
            "sma20": round(cur_sma20_s, 6),
            "rsi": _round_or_none(cur_rsi, 4),
            "stochastic_k": _round_or_none(cur_stoch_k, 4),
            "stochastic_d": _round_or_none(cur_stoch_d, 4),
        }
    else:
        short_trend = {
            "direction": "Neutral",
            "sma5": _round_or_none(_safe_last(sma5)) if n >= 5 else None,
            "sma20": None,
            "rsi": None,
            "stochastic_k": None,
            "stochastic_d": None,
        }

    # ------------------------------------------------------------------
    # Agreement scoring
    # ------------------------------------------------------------------
    directions: list[str] = []
    if long_available:
        directions.append(long_trend["direction"])
    if medium_available:
        directions.append(medium_trend["direction"])
    if short_available:
        directions.append(short_trend["direction"])

    bullish_count = sum(1 for d in directions if d == "Bullish")
    bearish_count = sum(1 for d in directions if d == "Bearish")
    tier_count = len(directions)

    if tier_count == 0:
        agreement_score = 0
        confluence_signal = "NEUTRAL"
        aligned_direction = "Neutral"
    else:
        agreement_score = max(bullish_count, bearish_count)

        if bullish_count == 3 and tier_count == 3:
            confluence_signal = "STRONG BULLISH"
            aligned_direction = "Bullish"
        elif bearish_count == 3 and tier_count == 3:
            confluence_signal = "STRONG BEARISH"
            aligned_direction = "Bearish"
        elif bullish_count == tier_count and tier_count >= 1:
            confluence_signal = "BULLISH"
            aligned_direction = "Bullish"
        elif bearish_count == tier_count and tier_count >= 1:
            confluence_signal = "BEARISH"
            aligned_direction = "Bearish"
        elif agreement_score >= 2:
            if bullish_count >= 2:
                confluence_signal = "BULLISH"
                aligned_direction = "Bullish"
            else:
                confluence_signal = "BEARISH"
                aligned_direction = "Bearish"
        elif bullish_count > 0 and bearish_count > 0:
            confluence_signal = "DIVERGENT"
            aligned_direction = "Mixed"
        else:
            confluence_signal = "NEUTRAL"
            aligned_direction = "Neutral"

    return {
        "long_trend": long_trend,
        "medium_trend": medium_trend,
        "short_trend": short_trend,
        "agreement_score": agreement_score,
        "confluence_signal": confluence_signal,
        "aligned_direction": aligned_direction,
    }


def _empty_result() -> dict:
    """Return an empty / default result for degenerate inputs."""
    return {
        "long_trend": {
            "direction": "Neutral",
            "sma50": None,
            "sma200": None,
            "slope_200d": None,
        },
        "medium_trend": {
            "direction": "Neutral",
            "sma20": None,
            "sma50": None,
            "macd": None,
            "macd_signal": None,
            "macd_histogram": None,
        },
        "short_trend": {
            "direction": "Neutral",
            "sma5": None,
            "sma20": None,
            "rsi": None,
            "stochastic_k": None,
            "stochastic_d": None,
        },
        "agreement_score": 0,
        "confluence_signal": "NEUTRAL",
        "aligned_direction": "Neutral",
    }
