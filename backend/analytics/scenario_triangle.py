"""
Layer 13 — Scenario Triangle (Best / Base / Worst).

Constructs three forward-looking scenarios by combining
outputs from previous layers with scenario-specific
assumptions about catalysts, volatility, and regime shifts.
"""
from __future__ import annotations

import numpy as np


def build_scenario_triangle(
    current_price: float,
    heston_result: dict | None = None,
    evt_result: dict | None = None,
    catalyst_result: dict | None = None,
    regime_result: dict | None = None,
    ml_result: dict | None = None,
    horizon_days: int = 60,
) -> dict:
    """
    Build best/base/worst scenario triangle from layer outputs.

    Args:
        current_price: Current stock price.
        heston_result: Output from Layer 4 (Heston model).
        evt_result: Output from Layer 6 (EVT).
        catalyst_result: Output from Layer 8 (catalyst tree).
        regime_result: Output from Layer 3 (regime detection).
        ml_result: Output from Layer 10 (ML meta-model).
        horizon_days: Forward horizon in trading days.

    Returns:
        Dict with best/base/worst scenarios, probability assignments.
    """
    # --- Extract inputs from prior layers (with defaults) ---
    if heston_result and "simulation" in heston_result:
        h = heston_result["simulation"]
        heston_95 = h.get("95th_percentile", current_price * 1.15)
        heston_50 = h.get("median_price", current_price * 1.02)
        heston_5 = h.get("5th_percentile", current_price * 0.88)
    else:
        heston_95 = current_price * 1.15
        heston_50 = current_price * 1.02
        heston_5 = current_price * 0.88

    tail_var = -0.05
    if evt_result and "crisis_adjusted_var_99" in evt_result:
        tail_var = evt_result["crisis_adjusted_var_99"]

    catalyst_upside = 0.55
    if catalyst_result and "upside_probability" in catalyst_result:
        catalyst_upside = catalyst_result["upside_probability"]

    regime_state = "Late-Cycle"
    drift_mod = 0.005
    if regime_result and "composite_state" in regime_result:
        regime_state = regime_result["composite_state"]
        drift_mod = regime_result.get("drift_modifier", 0.005)

    blended_prob = 0.5
    if ml_result and "blended_probability" in ml_result:
        blended_prob = ml_result["blended_probability"]

    # --- Scenario construction ---
    # Best case: favorable catalysts + momentum + regime tailwind
    best_return = (heston_95 / current_price - 1)
    best_return *= (1 + max(drift_mod, 0) * 2)  # regime boost
    best_price = current_price * (1 + best_return)

    # Base case: median outcome, moderate growth
    base_return = (heston_50 / current_price - 1)
    base_return += drift_mod
    base_price = current_price * (1 + base_return)

    # Worst case: tail risk + adverse catalysts + crisis
    worst_return = min(
        heston_5 / current_price - 1,
        tail_var,
    )
    if regime_state == "Crisis":
        worst_return *= 1.3
    worst_price = current_price * (1 + worst_return)

    # --- Probability assignments ---
    # Shift based on regime and ML signal
    if blended_prob > 0.6:
        p_best, p_base, p_worst = 0.30, 0.50, 0.20
    elif blended_prob > 0.45:
        p_best, p_base, p_worst = 0.25, 0.50, 0.25
    else:
        p_best, p_base, p_worst = 0.15, 0.45, 0.40

    # Regime adjustment
    if regime_state == "Expansion":
        p_best += 0.05
        p_worst -= 0.05
    elif regime_state == "Crisis":
        p_best -= 0.10
        p_worst += 0.10

    # Normalize
    total = p_best + p_base + p_worst
    p_best /= total
    p_base /= total
    p_worst /= total

    # --- Expected value ---
    ev = p_best * best_price + p_base * base_price + p_worst * worst_price
    ev_return = (ev / current_price - 1) * 100

    # --- Risk/reward ratio ---
    upside = best_price - current_price
    downside = current_price - worst_price
    risk_reward = upside / max(downside, 0.01)

    return {
        "scenarios": {
            "best": {
                "price": round(best_price, 2),
                "return_pct": round(best_return * 100, 2),
                "probability": round(p_best, 4),
                "description": f"Favorable catalysts, {regime_state} continues, momentum sustained",
            },
            "base": {
                "price": round(base_price, 2),
                "return_pct": round(base_return * 100, 2),
                "probability": round(p_base, 4),
                "description": f"Median outcome, current regime ({regime_state}) persists",
            },
            "worst": {
                "price": round(worst_price, 2),
                "return_pct": round(worst_return * 100, 2),
                "probability": round(p_worst, 4),
                "description": f"Tail risk event, adverse catalysts, potential regime shift",
            },
        },
        "expected_value": round(ev, 2),
        "expected_return_pct": round(ev_return, 2),
        "risk_reward_ratio": round(risk_reward, 2),
        "horizon_days": horizon_days,
        "regime_context": regime_state,
    }
