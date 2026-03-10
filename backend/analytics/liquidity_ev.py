"""
Liquidity-Aware Expected Value Analysis.

Estimates trading costs via spread proxies, Kyle's lambda price
impact, and slippage to produce a liquidity-adjusted expected
value for a given trade size.
"""

from __future__ import annotations

import numpy as np


def analyze_liquidity(
    returns: np.ndarray,
    volume: np.ndarray,
    current_price: float,
    trade_size: float = 10_000,
) -> dict:
    """
    Compute liquidity metrics and slippage-adjusted expected value.

    Args:
        returns: Array of daily log returns.
        volume: Array of daily share volumes (same length as returns).
        current_price: Most recent closing price.
        trade_size: Notional trade size in dollars.

    Returns:
        Dict with spread, Kyle's lambda, slippage, adjusted EV, and
        liquidity score.
    """
    returns = np.asarray(returns, dtype=float)
    volume = np.asarray(volume, dtype=float)

    if len(returns) < 20 or len(volume) < 20:
        return {"error": "Need >= 20 observations for liquidity analysis."}

    n = min(len(returns), len(volume))
    returns = returns[-n:]
    volume = volume[-n:]

    # ------------------------------------------------------------------
    # 1. Effective spread proxy (half-spread from mean absolute return)
    # ------------------------------------------------------------------
    abs_ret_mean = float(np.mean(np.abs(returns)))
    effective_spread_bps = abs_ret_mean * 10_000 / 2.0

    # ------------------------------------------------------------------
    # 2. Kyle's lambda — price impact coefficient
    #    Regress |r_i| on sqrt(V_i / V_bar) over last 60 observations
    # ------------------------------------------------------------------
    lookback = min(60, n)
    ret_tail = returns[-lookback:]
    vol_tail = volume[-lookback:]

    avg_volume = float(np.mean(vol_tail))
    if avg_volume <= 0:
        return {"error": "Average volume is zero; cannot compute liquidity."}

    y = np.abs(ret_tail)
    x = np.sqrt(vol_tail / avg_volume)

    # Guard against degenerate x
    if np.std(x) < 1e-12:
        kyles_lambda = 0.0
    else:
        # OLS: slope = cov(x,y) / var(x)
        x_mean = np.mean(x)
        y_mean = np.mean(y)
        cov_xy = float(np.mean((x - x_mean) * (y - y_mean)))
        var_x = float(np.var(x))
        kyles_lambda = cov_xy / var_x if var_x > 1e-15 else 0.0

    kyles_lambda = max(kyles_lambda, 0.0)  # lambda should be non-negative

    # ------------------------------------------------------------------
    # 3. Slippage estimate for the given trade_size
    # ------------------------------------------------------------------
    avg_dollar_volume = avg_volume * current_price
    if avg_dollar_volume <= 0:
        slippage_pct = 0.0
    else:
        slippage_pct = kyles_lambda * np.sqrt(trade_size / avg_dollar_volume)

    slippage_pct = float(slippage_pct)

    # ------------------------------------------------------------------
    # 4. Slippage-adjusted expected value
    # ------------------------------------------------------------------
    raw_ev = float(np.mean(returns)) * 252  # annualised
    adjusted_ev = raw_ev - slippage_pct * 252  # daily slippage * trading days

    # ------------------------------------------------------------------
    # 5. Liquidity score (0–100)
    #    Components: spread tightness, volume adequacy, low price impact
    # ------------------------------------------------------------------
    # Spread component: 40 pts max; tight <5 bps = 40, >50 bps = 0
    spread_score = max(0.0, min(40.0, 40.0 * (1.0 - effective_spread_bps / 50.0)))

    # Volume component: 30 pts max; daily dollar vol > $50M = 30
    vol_ratio = min(avg_dollar_volume / 50_000_000, 1.0) if avg_dollar_volume > 0 else 0.0
    volume_component = 30.0 * vol_ratio

    # Impact component: 30 pts max; lambda < 0.001 = 30, > 0.01 = 0
    if kyles_lambda <= 0.001:
        impact_score = 30.0
    elif kyles_lambda >= 0.01:
        impact_score = 0.0
    else:
        impact_score = 30.0 * (1.0 - (kyles_lambda - 0.001) / 0.009)

    liquidity_score = float(np.clip(spread_score + volume_component + impact_score, 0, 100))

    # Volume adequacy label
    if avg_dollar_volume >= 50_000_000:
        volume_adequacy = "High"
    elif avg_dollar_volume >= 5_000_000:
        volume_adequacy = "Medium"
    else:
        volume_adequacy = "Low"

    return {
        "effective_spread_bps": round(effective_spread_bps, 2),
        "kyles_lambda": round(kyles_lambda, 6),
        "estimated_slippage_pct": round(slippage_pct * 100, 4),
        "raw_ev_pct": round(raw_ev * 100, 2),
        "slippage_adjusted_ev_pct": round(adjusted_ev * 100, 2),
        "liquidity_score": round(liquidity_score, 1),
        "avg_dollar_volume": round(avg_dollar_volume, 2),
        "volume_adequacy": volume_adequacy,
    }
