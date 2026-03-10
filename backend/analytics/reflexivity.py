"""
Layer 11 — Reflexivity & Feedback Loop Detection.

Detects self-reinforcing feedback loops between price, options flow,
short interest, and sentiment using rolling correlations.
Based on Soros's reflexivity theory.
"""
from __future__ import annotations

import numpy as np


def detect_reflexivity(
    prices: np.ndarray,
    call_oi: np.ndarray | None = None,
    put_oi: np.ndarray | None = None,
    short_interest: np.ndarray | None = None,
    sentiment: np.ndarray | None = None,
    window: int = 20,
) -> dict:
    """
    Detect feedback loops in market microstructure.

    Args:
        prices: Daily closing prices.
        call_oi: Daily total call open interest series.
        put_oi: Daily total put open interest series.
        short_interest: Daily short interest series.
        sentiment: Daily sentiment score series [0, 1].
        window: Rolling correlation window.

    Returns:
        Dict with reflexivity risk level, detected loops, composite score.
    """
    if len(prices) < window + 5:
        return {"error": f"Need >= {window + 5} price observations."}

    T = len(prices)
    returns = np.diff(prices) / prices[:-1]
    rng = np.random.default_rng(seed=42)

    # Generate synthetic series if not provided
    if call_oi is None:
        call_oi = np.cumsum(rng.normal(100, 50, T)) + 50000
        call_oi = np.maximum(call_oi, 1000)
    if put_oi is None:
        put_oi = np.cumsum(rng.normal(80, 40, T)) + 40000
        put_oi = np.maximum(put_oi, 1000)
    if short_interest is None:
        short_interest = np.cumsum(rng.normal(0, 20, T)) + 10000
        short_interest = np.maximum(short_interest, 100)
    if sentiment is None:
        sentiment = 0.5 + 0.3 * np.tanh(returns.cumsum() * 5)
        sentiment = np.concatenate([[0.5], sentiment])

    # Trim to same length
    n = min(T, len(call_oi), len(put_oi), len(short_interest), len(sentiment))
    prices = prices[-n:]
    call_oi = call_oi[-n:]
    put_oi = put_oi[-n:]
    short_interest = short_interest[-n:]
    sentiment = sentiment[-n:]
    returns = np.diff(prices) / prices[:-1]

    # --- Compute deltas ---
    delta_call_oi = np.diff(call_oi)
    delta_put_oi = np.diff(put_oi)
    delta_si = np.diff(short_interest)
    delta_sentiment = np.diff(sentiment)

    # Trim to common length
    m = min(len(returns), len(delta_call_oi), len(delta_put_oi), len(delta_si), len(delta_sentiment))
    returns = returns[-m:]
    delta_call_oi = delta_call_oi[-m:]
    delta_put_oi = delta_put_oi[-m:]
    delta_si = delta_si[-m:]
    delta_sentiment = delta_sentiment[-m:]

    # --- Detect feedback loops ---
    loops = []

    # Loop 1: Price → Call OI (gamma squeeze potential)
    corr_price_calls = _rolling_corr(returns, delta_call_oi, window)
    if len(corr_price_calls) > 0:
        recent_corr = float(np.mean(corr_price_calls[-5:]))
        if abs(recent_corr) > 0.4:
            direction = "reinforcing" if recent_corr > 0 else "dampening"
            loops.append({
                "name": "Price → Call Flow",
                "type": "Gamma Squeeze",
                "correlation": round(recent_corr, 4),
                "direction": direction,
                "strength": round(abs(recent_corr), 4),
            })

    # Loop 2: Price → Short Covering
    corr_price_si = _rolling_corr(returns, -delta_si, window)
    if len(corr_price_si) > 0:
        recent_corr = float(np.mean(corr_price_si[-5:]))
        if abs(recent_corr) > 0.4:
            direction = "reinforcing" if recent_corr > 0 else "dampening"
            loops.append({
                "name": "Price → Short Covering",
                "type": "Short Squeeze",
                "correlation": round(recent_corr, 4),
                "direction": direction,
                "strength": round(abs(recent_corr), 4),
            })

    # Loop 3: Price → Sentiment → Price
    corr_price_sent = _rolling_corr(returns, delta_sentiment, window)
    if len(corr_price_sent) > 0:
        recent_corr = float(np.mean(corr_price_sent[-5:]))
        if abs(recent_corr) > 0.35:
            direction = "reinforcing" if recent_corr > 0 else "dampening"
            loops.append({
                "name": "Price → Sentiment",
                "type": "Narrative Momentum",
                "correlation": round(recent_corr, 4),
                "direction": direction,
                "strength": round(abs(recent_corr), 4),
            })

    # Loop 4: Put/Call ratio → Price
    pcr = put_oi / np.maximum(call_oi, 1)
    delta_pcr = np.diff(pcr)[-m:]
    corr_pcr_price = _rolling_corr(-delta_pcr, returns, window)
    if len(corr_pcr_price) > 0:
        recent_corr = float(np.mean(corr_pcr_price[-5:]))
        if abs(recent_corr) > 0.35:
            direction = "reinforcing" if recent_corr > 0 else "dampening"
            loops.append({
                "name": "Options Skew → Price",
                "type": "Volatility Feedback",
                "correlation": round(recent_corr, 4),
                "direction": direction,
                "strength": round(abs(recent_corr), 4),
            })

    # --- Composite score ---
    if loops:
        reinforcing = [l for l in loops if l["direction"] == "reinforcing"]
        score = sum(l["strength"] for l in reinforcing) / max(len(loops), 1) * 100
    else:
        score = 0.0

    score = float(np.clip(score, 0, 100))

    if score > 60:
        risk_level = "High"
    elif score > 30:
        risk_level = "Medium"
    else:
        risk_level = "Low"

    return {
        "reflexivity_risk_level": risk_level,
        "reflexivity_score": round(score, 1),
        "feedback_loops": loops,
        "n_active_loops": len(loops),
        "n_reinforcing": len([l for l in loops if l["direction"] == "reinforcing"]),
        "dominant_loop": loops[0]["name"] if loops else "None",
    }


def _rolling_corr(x: np.ndarray, y: np.ndarray, window: int) -> np.ndarray:
    """Compute rolling Pearson correlation."""
    n = min(len(x), len(y))
    if n < window:
        if n >= 5:
            return np.array([float(np.corrcoef(x[-n:], y[-n:])[0, 1])])
        return np.array([])

    x = x[-n:]
    y = y[-n:]
    corrs = []
    for i in range(window, n):
        xi = x[i - window:i]
        yi = y[i - window:i]
        sx = np.std(xi)
        sy = np.std(yi)
        if sx > 1e-10 and sy > 1e-10:
            c = float(np.corrcoef(xi, yi)[0, 1])
            if not np.isnan(c):
                corrs.append(c)

    return np.array(corrs) if corrs else np.array([])
