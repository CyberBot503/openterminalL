"""Order Flow Analysis (Volume-Weighted Proxy from OHLCV).

Approximates order flow dynamics using standard OHLCV data when Level 3
market data is unavailable.  Computes VWAP, cumulative delta proxy,
order flow imbalance, absorption detection, and institutional flow proxies.

Ultra-tier analytics module for OpenTerminal.
"""

from __future__ import annotations

import numpy as np


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _rolling_vwap(
    highs: np.ndarray,
    lows: np.ndarray,
    closes: np.ndarray,
    volumes: np.ndarray,
    window: int,
) -> np.ndarray:
    """Rolling volume-weighted average price over *window* bars."""
    n = len(closes)
    typical = (highs + lows + closes) / 3.0
    tp_vol = typical * volumes

    vwap = np.full(n, np.nan, dtype=np.float64)
    for i in range(window - 1, n):
        start = i - window + 1
        vol_sum = np.sum(volumes[start : i + 1])
        if vol_sum == 0:
            vwap[i] = typical[i]
        else:
            vwap[i] = np.sum(tp_vol[start : i + 1]) / vol_sum
    return vwap


def _classify_bars(
    closes: np.ndarray,
    volumes: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """Classify each bar as up-volume or down-volume.

    Uses close-to-close comparison (close > prev_close => up).
    First bar is classified by sign of (close - open) approximation;
    since we may lack open data, we default the first bar to neutral
    (split volume equally).

    Returns
    -------
    up_volumes, down_volumes : np.ndarray
    """
    n = len(closes)
    up_vol = np.zeros(n, dtype=np.float64)
    down_vol = np.zeros(n, dtype=np.float64)

    # First bar: split equally (no reference point)
    up_vol[0] = volumes[0] / 2.0
    down_vol[0] = volumes[0] / 2.0

    for i in range(1, n):
        if closes[i] > closes[i - 1]:
            up_vol[i] = volumes[i]
        elif closes[i] < closes[i - 1]:
            down_vol[i] = volumes[i]
        else:
            # Flat bar — split evenly
            up_vol[i] = volumes[i] / 2.0
            down_vol[i] = volumes[i] / 2.0

    return up_vol, down_vol


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def analyze_order_flow(
    closes: np.ndarray | list[float],
    highs: np.ndarray | list[float],
    lows: np.ndarray | list[float],
    volumes: np.ndarray | list[float],
    window: int = 20,
) -> dict:
    """Analyze order flow using OHLCV proxy methods.

    Parameters
    ----------
    closes : array-like
        Closing prices (oldest first).
    highs : array-like
        High prices.
    lows : array-like
        Low prices.
    volumes : array-like
        Trading volume.
    window : int
        Lookback window for rolling calculations (default 20).

    Returns
    -------
    dict
        Order flow analysis results.  See module docstring for schema.
    """
    closes = np.asarray(closes, dtype=np.float64)
    highs = np.asarray(highs, dtype=np.float64)
    lows = np.asarray(lows, dtype=np.float64)
    volumes = np.asarray(volumes, dtype=np.float64)

    # Align lengths
    min_len = min(len(closes), len(highs), len(lows), len(volumes))
    if min_len == 0:
        return _empty_result()

    closes = closes[:min_len]
    highs = highs[:min_len]
    lows = lows[:min_len]
    volumes = volumes[:min_len]
    n = min_len

    # Sanitize: replace zero/negative volumes with a tiny value
    volumes = np.where(volumes > 0, volumes, 1.0)

    # Clamp window to available data
    effective_window = min(window, n)

    # ------------------------------------------------------------------
    # 1. VWAP (rolling)
    # ------------------------------------------------------------------
    vwap_arr = _rolling_vwap(highs, lows, closes, volumes, effective_window)
    current_vwap = float(vwap_arr[-1]) if not np.isnan(vwap_arr[-1]) else float(closes[-1])
    current_price = float(closes[-1])

    price_vs_vwap = "Above" if current_price >= current_vwap else "Below"
    if current_vwap != 0:
        price_vwap_spread_pct = round(
            (current_price - current_vwap) / current_vwap * 100.0, 4
        )
    else:
        price_vwap_spread_pct = 0.0

    # ------------------------------------------------------------------
    # 2. Cumulative delta proxy
    # ------------------------------------------------------------------
    up_vol, down_vol = _classify_bars(closes, volumes)
    bar_delta = up_vol - down_vol
    cumulative_delta = float(np.sum(bar_delta))

    # Rolling delta over the window
    if n >= effective_window:
        rolling_delta = float(np.sum(bar_delta[-effective_window:]))
    else:
        rolling_delta = cumulative_delta

    if rolling_delta > 0:
        delta_trend = "Buying Pressure"
    elif rolling_delta < 0:
        delta_trend = "Selling Pressure"
    else:
        delta_trend = "Balanced"

    # ------------------------------------------------------------------
    # 3. Volume-weighted order flow imbalance (OFI)
    # ------------------------------------------------------------------
    if n >= effective_window:
        window_up = np.sum(up_vol[-effective_window:])
        window_down = np.sum(down_vol[-effective_window:])
        total_window_vol = window_up + window_down
    else:
        window_up = np.sum(up_vol)
        window_down = np.sum(down_vol)
        total_window_vol = window_up + window_down

    if total_window_vol > 0:
        order_flow_imbalance = round(
            float((window_up - window_down) / total_window_vol), 4
        )
    else:
        order_flow_imbalance = 0.0

    # ------------------------------------------------------------------
    # 4. Absorption detection
    # ------------------------------------------------------------------
    avg_volume = float(np.mean(volumes))
    ranges = highs - lows
    avg_range = float(np.mean(ranges)) if np.mean(ranges) > 0 else 1e-10

    lookback_absorption = min(10, n)
    absorption_events = 0
    for i in range(n - lookback_absorption, n):
        is_high_volume = volumes[i] > 2.0 * avg_volume
        bar_range = highs[i] - lows[i]
        is_small_range = bar_range < 0.5 * avg_range
        if is_high_volume and is_small_range:
            absorption_events += 1

    # Determine absorption signal
    if absorption_events >= 2:
        # Check direction: if price was rising into absorption => Distribution
        # If price was falling into absorption => Accumulation
        recent_trend = closes[-1] - closes[-lookback_absorption] if n >= lookback_absorption else 0.0
        if recent_trend < 0:
            absorption_signal = "Accumulation"
        elif recent_trend > 0:
            absorption_signal = "Distribution"
        else:
            absorption_signal = "Accumulation"  # default: large volume absorbing at support
    elif absorption_events == 1:
        recent_trend = closes[-1] - closes[-lookback_absorption] if n >= lookback_absorption else 0.0
        if recent_trend < 0:
            absorption_signal = "Accumulation"
        elif recent_trend > 0:
            absorption_signal = "Distribution"
        else:
            absorption_signal = "None"
    else:
        absorption_signal = "None"

    # ------------------------------------------------------------------
    # 5. Institutional flow proxy
    # ------------------------------------------------------------------
    inst_threshold = 1.5 * avg_volume
    inst_buying_days = 0
    inst_selling_days = 0

    for i in range(1, n):
        if volumes[i] > inst_threshold:
            price_change = closes[i] - closes[i - 1]
            if price_change > 0:
                inst_buying_days += 1
            elif price_change < 0:
                inst_selling_days += 1

    # ------------------------------------------------------------------
    # 6. Composite flow bias
    # ------------------------------------------------------------------
    bias_score = 0.0

    # OFI contribution (-1 to +1) => scale to -2 to +2
    bias_score += order_flow_imbalance * 2.0

    # Delta trend contribution
    if delta_trend == "Buying Pressure":
        bias_score += 1.0
    elif delta_trend == "Selling Pressure":
        bias_score -= 1.0

    # VWAP contribution
    if price_vs_vwap == "Above":
        bias_score += 0.5
    else:
        bias_score -= 0.5

    # Institutional flow contribution
    inst_net = inst_buying_days - inst_selling_days
    inst_total = inst_buying_days + inst_selling_days
    if inst_total > 0:
        inst_ratio = inst_net / inst_total  # -1 to +1
        bias_score += inst_ratio

    # Map bias_score to label (range roughly -4.5 to +4.5)
    if bias_score >= 2.5:
        flow_bias = "Strong Buy"
    elif bias_score >= 1.0:
        flow_bias = "Buy"
    elif bias_score <= -2.5:
        flow_bias = "Strong Sell"
    elif bias_score <= -1.0:
        flow_bias = "Sell"
    else:
        flow_bias = "Neutral"

    return {
        "vwap": round(current_vwap, 6),
        "price_vs_vwap": price_vs_vwap,
        "price_vwap_spread_pct": price_vwap_spread_pct,
        "cumulative_delta": round(cumulative_delta, 2),
        "delta_trend": delta_trend,
        "order_flow_imbalance": order_flow_imbalance,
        "absorption_events": absorption_events,
        "absorption_signal": absorption_signal,
        "institutional_buying_days": inst_buying_days,
        "institutional_selling_days": inst_selling_days,
        "flow_bias": flow_bias,
    }


def _empty_result() -> dict:
    """Return a default result for degenerate / empty inputs."""
    return {
        "vwap": 0.0,
        "price_vs_vwap": "Below",
        "price_vwap_spread_pct": 0.0,
        "cumulative_delta": 0.0,
        "delta_trend": "Balanced",
        "order_flow_imbalance": 0.0,
        "absorption_events": 0,
        "absorption_signal": "None",
        "institutional_buying_days": 0,
        "institutional_selling_days": 0,
        "flow_bias": "Neutral",
    }
