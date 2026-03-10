"""
Layer 6 — Extreme Value Theory + Liquidity Cascade.

Fits a Generalized Pareto Distribution to the tail of returns,
then applies a liquidity cascade multiplier based on volume,
leverage, and credit conditions.
"""
from __future__ import annotations

import numpy as np
from scipy.stats import genpareto


def run_evt_analysis(
    returns: np.ndarray,
    dollar_volume: np.ndarray | None = None,
    leverage_ratio: float = 1.0,
    credit_spread: float = 1.5,
    tail_percentile: float = 5.0,
) -> dict:
    """
    Extreme Value Theory tail risk analysis with liquidity cascade.

    Args:
        returns: Daily returns array.
        dollar_volume: Daily dollar volume (optional).
        leverage_ratio: Portfolio leverage ratio.
        credit_spread: OAS spread in percentage points.
        tail_percentile: Percentile threshold for tail (default 5%).

    Returns:
        Dict with tail VaR, crisis-adjusted VaR, cascade multiplier, GPD params.
    """
    if len(returns) < 50:
        return {"error": "Need >= 50 returns for EVT analysis."}

    losses = -returns
    threshold = float(np.percentile(losses, 100 - tail_percentile))
    exceedances = losses[losses > threshold] - threshold

    if len(exceedances) < 5:
        return {"error": "Insufficient tail observations for GPD fit."}

    try:
        c, loc, scale = genpareto.fit(exceedances, floc=0)
    except Exception:
        c, scale = 0.1, float(np.std(exceedances))

    tail_var_95 = float(threshold + scale * ((20 * tail_percentile / 100) ** (-c) - 1) / c) if abs(c) > 1e-8 else float(threshold + scale * np.log(20))
    tail_var_99 = float(threshold + scale * ((100 * tail_percentile / 100) ** (-c) - 1) / c) if abs(c) > 1e-8 else float(threshold + scale * np.log(100))
    expected_shortfall = tail_var_99 * 1.15

    # --- Liquidity cascade multiplier ---
    volume_stress = 0.0
    if dollar_volume is not None and len(dollar_volume) >= 20:
        recent_vol = float(np.mean(dollar_volume[-5:]))
        avg_vol = float(np.mean(dollar_volume[-60:])) if len(dollar_volume) >= 60 else float(np.mean(dollar_volume))
        if avg_vol > 0:
            vol_ratio = recent_vol / avg_vol
            if vol_ratio < 0.5:
                volume_stress = 0.2
            elif vol_ratio < 0.8:
                volume_stress = 0.1

    leverage_stress = min(0.15, max(0.0, (leverage_ratio - 1.0) * 0.15))
    credit_stress = 0.0
    if credit_spread > 3.0:
        credit_stress = 0.15
    elif credit_spread > 2.0:
        credit_stress = 0.08

    cascade_multiplier = 1.0 + volume_stress + leverage_stress + credit_stress
    cascade_multiplier = float(np.clip(cascade_multiplier, 1.0, 1.5))

    crisis_var_99 = tail_var_99 * cascade_multiplier

    return {
        "gpd_params": {
            "shape": round(float(c), 4),
            "scale": round(float(scale), 4),
            "threshold": round(threshold, 4),
            "n_exceedances": int(len(exceedances)),
        },
        "tail_var_95": round(-tail_var_95, 4),
        "tail_var_99": round(-tail_var_99, 4),
        "expected_shortfall_99": round(-expected_shortfall, 4),
        "crisis_adjusted_var_99": round(-crisis_var_99, 4),
        "cascade_multiplier": round(cascade_multiplier, 4),
        "cascade_components": {
            "volume_stress": round(volume_stress, 4),
            "leverage_stress": round(leverage_stress, 4),
            "credit_stress": round(credit_stress, 4),
        },
    }
