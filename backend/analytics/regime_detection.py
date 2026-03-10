"""
Layer 3 — Regime Detection & Liquidity Impulse.

Rule-based scoring combining VIX level, credit spread, yield
curve slope, and momentum to produce a composite regime state.
Includes Hurst exponent for trend persistence detection.
"""
from __future__ import annotations

import numpy as np


def detect_regime(
    returns: np.ndarray,
    volume: np.ndarray | None = None,
    vix_level: float = 20.0,
    credit_spread: float = 1.5,
    yield_curve_slope: float = 0.5,
) -> dict:
    """
    Determine market regime from multiple indicators.

    Args:
        returns: Daily stock returns.
        volume: Daily dollar volume (optional).
        vix_level: Current VIX index level.
        credit_spread: OAS spread in percentage points.
        yield_curve_slope: 10Y - 2Y spread in percentage points.

    Returns:
        Dict with composite_state, drift_modifier, vol_modifier, hurst, scores.
    """
    if len(returns) < 20:
        return {"error": "Need >= 20 returns for regime detection."}

    if vix_level < 15:
        vix_score, vix_label = 4, "Low Vol"
    elif vix_level < 25:
        vix_score, vix_label = 3, "Normal"
    elif vix_level < 35:
        vix_score, vix_label = 2, "Elevated"
    else:
        vix_score, vix_label = 1, "Crisis"

    if credit_spread < 1.0:
        credit_score = 4
    elif credit_spread < 2.0:
        credit_score = 3
    elif credit_spread < 4.0:
        credit_score = 2
    else:
        credit_score = 1

    if yield_curve_slope > 1.0:
        curve_score = 4
    elif yield_curve_slope > 0:
        curve_score = 3
    elif yield_curve_slope > -0.5:
        curve_score = 2
    else:
        curve_score = 1

    cumulative_20d = float(np.sum(returns[-20:]))
    if cumulative_20d > 0.05:
        momentum_score = 4
    elif cumulative_20d > 0:
        momentum_score = 3
    elif cumulative_20d > -0.05:
        momentum_score = 2
    else:
        momentum_score = 1

    if volume is not None and len(volume) >= 20:
        vol_ratio = float(np.mean(volume[-5:]) / max(np.mean(volume[-20:]), 1))
        volume_score = 4 if vol_ratio > 1.3 else 3 if vol_ratio > 1.0 else 2 if vol_ratio > 0.7 else 1
    else:
        vol_ratio = 1.0
        volume_score = 3

    composite_score = (
        0.30 * vix_score
        + 0.25 * credit_score
        + 0.20 * curve_score
        + 0.15 * momentum_score
        + 0.10 * volume_score
    )

    if composite_score >= 3.5:
        state, drift_mod, vol_mod = "Expansion", 0.02, 0.85
    elif composite_score >= 2.5:
        state, drift_mod, vol_mod = "Late-Cycle", 0.005, 1.0
    elif composite_score >= 1.5:
        state, drift_mod, vol_mod = "Contraction", -0.01, 1.25
    else:
        state, drift_mod, vol_mod = "Crisis", -0.03, 1.6

    hurst = _hurst_exponent(returns)
    if hurst > 0.6:
        trend_label = "Trending"
    elif hurst < 0.4:
        trend_label = "Mean-Reverting"
    else:
        trend_label = "Random Walk"

    return {
        "composite_state": state,
        "composite_score": round(composite_score, 2),
        "drift_modifier": drift_mod,
        "vol_modifier": vol_mod,
        "hurst_exponent": round(hurst, 4),
        "trend_persistence": trend_label,
        "sub_scores": {
            "vix": {"score": vix_score, "label": vix_label, "value": vix_level},
            "credit": {"score": credit_score, "value": credit_spread},
            "yield_curve": {"score": curve_score, "value": yield_curve_slope},
            "momentum": {"score": momentum_score, "value": round(cumulative_20d * 100, 2)},
            "volume": {"score": volume_score, "value": round(vol_ratio, 2)},
        },
    }


def _hurst_exponent(ts: np.ndarray, max_lag: int | None = None) -> float:
    """Rescaled range (R/S) analysis for Hurst exponent."""
    n = len(ts)
    if n < 20:
        return 0.5

    if max_lag is None:
        max_lag = min(n // 2, 100)

    lags = []
    rs_values = []

    for lag in range(10, max_lag + 1, max(1, (max_lag - 10) // 20)):
        chunks = n // lag
        if chunks < 1:
            continue
        rs_list = []
        for i in range(chunks):
            chunk = ts[i * lag : (i + 1) * lag]
            mean_chunk = np.mean(chunk)
            deviate = np.cumsum(chunk - mean_chunk)
            R = float(np.max(deviate) - np.min(deviate))
            S = float(np.std(chunk, ddof=1)) if len(chunk) > 1 else 1e-10
            if S > 1e-10:
                rs_list.append(R / S)
        if rs_list:
            lags.append(lag)
            rs_values.append(np.mean(rs_list))

    if len(lags) < 3:
        return 0.5

    log_lags = np.log(lags)
    log_rs = np.log(rs_values)
    try:
        coeffs = np.polyfit(log_lags, log_rs, 1)
        hurst = float(np.clip(coeffs[0], 0.0, 1.0))
    except (np.linalg.LinAlgError, ValueError):
        hurst = 0.5

    return hurst
