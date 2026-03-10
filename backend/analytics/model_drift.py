"""
Layer 15 — Model Drift & Governance.

Monitors the consistency and reliability of outputs from
all previous layers. Flags stale data, parameter instability,
conflicting signals, and overall model confidence.
"""
from __future__ import annotations

import numpy as np
from datetime import datetime, timezone


def assess_model_drift(
    layer_results: dict,
    data_timestamps: dict | None = None,
) -> dict:
    """
    Assess model drift and governance across all layers.

    Args:
        layer_results: Dict mapping layer names to their output dicts.
        data_timestamps: Dict mapping data source names to last-updated timestamps.

    Returns:
        Dict with overall confidence, data freshness, signal consistency, flags.
    """
    flags = []
    confidence_penalties = []
    now = datetime.now(timezone.utc)

    # --- Data freshness check ---
    freshness_scores = {}
    if data_timestamps:
        for source, ts in data_timestamps.items():
            if isinstance(ts, str):
                try:
                    ts = datetime.fromisoformat(ts.replace("Z", "+00:00"))
                except ValueError:
                    freshness_scores[source] = {"status": "unknown", "age_hours": -1}
                    continue

            age = (now - ts).total_seconds() / 3600
            if age > 24:
                freshness_scores[source] = {"status": "stale", "age_hours": round(age, 1)}
                flags.append(f"Stale data: {source} ({round(age, 1)}h old)")
                confidence_penalties.append(0.05)
            elif age > 4:
                freshness_scores[source] = {"status": "aging", "age_hours": round(age, 1)}
                confidence_penalties.append(0.02)
            else:
                freshness_scores[source] = {"status": "fresh", "age_hours": round(age, 1)}

    # --- Parameter stability checks ---
    # Check Heston params for instability
    heston = layer_results.get("heston", {})
    if "params" in heston:
        p = heston["params"]
        if p.get("xi", 0) > 2.0:
            flags.append("Heston vol-of-vol (xi) unusually high — model may be unstable")
            confidence_penalties.append(0.05)
        if p.get("kappa", 0) > 15:
            flags.append("Heston mean-reversion (kappa) extreme — calibration may be unreliable")
            confidence_penalties.append(0.03)

    # Check EVT shape parameter
    evt = layer_results.get("evt", {})
    if "gpd_params" in evt:
        shape = evt["gpd_params"].get("shape", 0)
        if shape > 0.5:
            flags.append("EVT shape parameter > 0.5 — heavy tail, extreme risk")
            confidence_penalties.append(0.03)
        if evt["gpd_params"].get("n_exceedances", 0) < 10:
            flags.append("EVT fit based on few exceedances — tail estimate uncertain")
            confidence_penalties.append(0.05)

    # --- Signal consistency check ---
    signals = {}

    # ML signal
    ml = layer_results.get("ml_meta_model", {})
    if "signal" in ml:
        signals["ML Meta-Model"] = ml["signal"]

    # Regime signal
    regime = layer_results.get("regime_detection", {})
    if "composite_state" in regime:
        state = regime["composite_state"]
        if state == "Expansion":
            signals["Regime"] = "Bullish"
        elif state in ("Late-Cycle",):
            signals["Regime"] = "Neutral"
        else:
            signals["Regime"] = "Bearish"

    # Heston forward
    if "simulation" in heston:
        median_ret = (heston["simulation"].get("median_price", 100) / max(heston["simulation"].get("mean_price", 100), 1) - 1)
        if heston["simulation"].get("median_price", 0) > heston["simulation"].get("mean_price", 0) * 0.98:
            signals["Heston Forward"] = "Mildly Bullish"
        else:
            signals["Heston Forward"] = "Neutral"

    # Catalyst
    catalyst = layer_results.get("catalyst_tree", {})
    if "upside_probability" in catalyst:
        up = catalyst["upside_probability"]
        if up > 0.6:
            signals["Catalysts"] = "Bullish"
        elif up > 0.4:
            signals["Catalysts"] = "Neutral"
        else:
            signals["Catalysts"] = "Bearish"

    # Check for contradictions
    bullish_count = sum(1 for v in signals.values() if "Bullish" in v)
    bearish_count = sum(1 for v in signals.values() if "Bearish" in v)

    if bullish_count > 0 and bearish_count > 0:
        contradiction_ratio = min(bullish_count, bearish_count) / max(len(signals), 1)
        if contradiction_ratio > 0.3:
            flags.append(f"Conflicting signals: {bullish_count} bullish vs {bearish_count} bearish")
            confidence_penalties.append(0.08)

    # --- Overall confidence ---
    base_confidence = 0.85
    total_penalty = sum(confidence_penalties)
    overall_confidence = max(0.3, base_confidence - total_penalty)

    # Confidence tier
    if overall_confidence > 0.75:
        confidence_tier = "High"
    elif overall_confidence > 0.55:
        confidence_tier = "Medium"
    else:
        confidence_tier = "Low"

    return {
        "overall_confidence": round(overall_confidence, 4),
        "confidence_tier": confidence_tier,
        "data_freshness": freshness_scores,
        "signal_consistency": signals,
        "flags": flags,
        "n_flags": len(flags),
        "confidence_penalties": round(total_penalty, 4),
        "layers_reporting": list(layer_results.keys()),
        "n_layers_complete": len(layer_results),
    }
