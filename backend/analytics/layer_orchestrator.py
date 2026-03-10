"""
Layer Orchestrator — Coordinates all 16 analysis layers.

Runs layers in dependency order with maximum parallelism:
  Phase A (parallel): Layers 1-9 (independent)
  Phase B (sequential): Layer 10 (depends on 2-9)
  Phase C (parallel): Layers 11-12
  Phase D (sequential): Layer 13 (depends on 3,4,6,8,10)
  Phase E (parallel): Layers 14-15
"""
from __future__ import annotations

import asyncio
import time
from typing import Any, Callable

import numpy as np


async def run_all_layers(
    returns: np.ndarray,
    current_price: float,
    volume: np.ndarray | None = None,
    options_data: list[dict] | None = None,
    progress_callback: Callable[[int, str], Any] | None = None,
    tier: str = "STANDARD",
    ticker: str | None = None,
) -> dict:
    """
    Run the complete 16-layer analysis pipeline.

    Args:
        returns: Daily stock returns.
        current_price: Current stock price.
        volume: Daily trading volume.
        options_data: Options chain data.
        progress_callback: async callback(layer_num, message) for progress updates.

    Returns:
        Dict mapping layer names to their output dicts.
    """
    results = {}
    start = time.time()

    async def _report(layer: int, msg: str):
        if progress_callback:
            await progress_callback(layer, msg)

    # ---- Layer 1: Data Validation ----
    await _report(1, "Validating data integrity...")
    results["data_validation"] = _validate_data(returns, current_price, volume)

    if results["data_validation"].get("error"):
        return results

    annual_vol = float(np.std(returns) * np.sqrt(252))

    # ---- Phase A: Independent layers (parallel) ----
    await _report(2, "Running macro PCA, regime detection, Heston, local vol, EVT, squeeze, catalysts, correlations...")

    from analytics.macro_factors import extract_macro_factors
    from analytics.regime_detection import detect_regime
    from analytics.heston import run_heston_model
    from analytics.local_vol import calibrate_local_vol
    from analytics.evt import run_evt_analysis
    from analytics.squeeze_sim import run_squeeze_simulation
    from analytics.catalyst_tree import build_catalyst_tree
    from analytics.correlation_dynamics import analyze_correlation_dynamics

    loop = asyncio.get_event_loop()

    phase_a = await asyncio.gather(
        loop.run_in_executor(None, extract_macro_factors, returns),
        loop.run_in_executor(None, detect_regime, returns, volume),
        loop.run_in_executor(None, run_heston_model, returns, current_price),
        loop.run_in_executor(None, calibrate_local_vol, current_price, 0.05, options_data, returns),
        loop.run_in_executor(None, run_evt_analysis, returns, volume),
        loop.run_in_executor(None, run_squeeze_simulation),
        loop.run_in_executor(None, build_catalyst_tree, current_price, annual_vol),
        loop.run_in_executor(None, analyze_correlation_dynamics, returns),
        return_exceptions=True,
    )

    layer_names_a = [
        "macro_factors", "regime_detection", "heston", "local_vol",
        "evt", "squeeze_sim", "catalyst_tree", "correlation_dynamics",
    ]

    for name, result in zip(layer_names_a, phase_a):
        if isinstance(result, Exception):
            results[name] = {"error": str(result)}
        else:
            results[name] = result

    # ---- Phase B: ML Meta-Model (depends on layers 2-9) ----
    await _report(10, "Training ML meta-model...")

    from analytics.ml_meta_model import run_ml_meta_model

    regime = results.get("regime_detection", {})
    macro = results.get("macro_factors", {})
    heston = results.get("heston", {})
    local_vol = results.get("local_vol", {})
    evt = results.get("evt", {})
    squeeze = results.get("squeeze_sim", {})
    catalyst = results.get("catalyst_tree", {})
    corr = results.get("correlation_dynamics", {})

    # Stochastic up prob from Heston
    stochastic_prob = 0.5
    if "simulation" in heston:
        median_ret = (heston["simulation"].get("median_price", current_price) - current_price) / current_price
        stochastic_prob = 0.5 + median_ret * 2  # simple mapping
        stochastic_prob = float(np.clip(stochastic_prob, 0.1, 0.9))

    ml_features = {
        "regime_score": regime.get("composite_score", 2.5),
        "hurst": regime.get("hurst_exponent", 0.5),
        "factor_r_squared": macro.get("r_squared", 0.3),
        "heston_median_return": (heston.get("simulation", {}).get("median_price", current_price) - current_price) / current_price if "simulation" in heston else 0.0,
        "surface_divergence": local_vol.get("surface_divergence_score", 0.3),
        "tail_var_99": evt.get("tail_var_99", -0.03),
        "squeeze_instability": squeeze.get("squeeze_instability_index", 30.0),
        "catalyst_upside_prob": catalyst.get("upside_probability", 0.5),
        "avg_correlation": corr.get("avg_abs_correlation", 0.5),
        "momentum_20d": float(np.sum(returns[-20:])) if len(returns) >= 20 else 0.0,
        "vol_regime": annual_vol,
    }

    try:
        results["ml_meta_model"] = await loop.run_in_executor(
            None, run_ml_meta_model, ml_features, stochastic_prob,
        )
    except Exception as e:
        results["ml_meta_model"] = {"error": str(e)}

    # ---- Phase C: Reflexivity + Portfolio (parallel) ----
    await _report(11, "Detecting feedback loops, optimizing portfolio...")

    from analytics.reflexivity import detect_reflexivity
    from analytics.portfolio_opt import optimize_portfolio

    prices = _returns_to_prices(returns, current_price)

    phase_c = await asyncio.gather(
        loop.run_in_executor(None, detect_reflexivity, prices),
        loop.run_in_executor(None, optimize_portfolio, returns),
        return_exceptions=True,
    )

    layer_names_c = ["reflexivity", "portfolio_opt"]
    for name, result in zip(layer_names_c, phase_c):
        if isinstance(result, Exception):
            results[name] = {"error": str(result)}
        else:
            results[name] = result

    # ---- Phase D: Scenario Triangle (depends on 3,4,6,8,10) ----
    await _report(13, "Building scenario triangle...")

    from analytics.scenario_triangle import build_scenario_triangle

    try:
        results["scenario_triangle"] = await loop.run_in_executor(
            None, build_scenario_triangle,
            current_price,
            results.get("heston"),
            results.get("evt"),
            results.get("catalyst_tree"),
            results.get("regime_detection"),
            results.get("ml_meta_model"),
        )
    except Exception as e:
        results["scenario_triangle"] = {"error": str(e)}

    # ---- Phase E: Stress Test + Model Drift (parallel) ----
    await _report(14, "Running stress tests, assessing model drift...")

    from analytics.stress_test import run_stress_test
    from analytics.model_drift import assess_model_drift

    beta = macro.get("factor_betas", {}).get("Growth", 1.0)

    phase_e = await asyncio.gather(
        loop.run_in_executor(None, run_stress_test, current_price, annual_vol, abs(beta)),
        loop.run_in_executor(None, assess_model_drift, results),
        return_exceptions=True,
    )

    layer_names_e = ["stress_test", "model_drift"]
    for name, result in zip(layer_names_e, phase_e):
        if isinstance(result, Exception):
            results[name] = {"error": str(result)}
        else:
            results[name] = result

    # ---- Phase F: Pro Modules (PRO and ULTRA tiers) ----
    if tier in ("PRO", "ULTRA"):
        await _report(17, "Running Pro analytics modules...")

        from analytics.liquidity_ev import analyze_liquidity
        from analytics.ensemble_forecast import run_ensemble_forecast
        from analytics.sector_rotation import analyze_sector_rotation

        # Need prices/volumes for these
        prices = _returns_to_prices(returns, current_price)
        vol_data = volume if volume is not None else np.ones(len(returns)) * 1000000

        phase_f = await asyncio.gather(
            loop.run_in_executor(None, analyze_liquidity, returns, vol_data, current_price),
            loop.run_in_executor(None, run_ensemble_forecast, returns),
            loop.run_in_executor(None, analyze_sector_rotation, returns, None, None, None),
            return_exceptions=True,
        )

        pro_names = ["liquidity_ev", "ensemble_forecast", "sector_rotation"]
        for name, result in zip(pro_names, phase_f):
            if isinstance(result, Exception):
                results[name] = {"error": str(result)}
            else:
                results[name] = result

    # ---- Phase G: Ultra Modules (ULTRA tier only) ----
    if tier == "ULTRA":
        await _report(18, "Running Ultra analytics modules...")

        from analytics.confluence_tiers import compute_confluence
        from analytics.order_flow import analyze_order_flow
        from analytics.crypto_intel import analyze_crypto_intel

        prices = _returns_to_prices(returns, current_price)
        vol_data = volume if volume is not None else np.ones(len(returns)) * 1000000
        # Need highs/lows - approximate from prices
        highs = prices * (1 + np.abs(returns) * 0.5)
        lows = prices * (1 - np.abs(returns) * 0.5)

        phase_g = await asyncio.gather(
            loop.run_in_executor(None, compute_confluence, prices, highs, lows, vol_data),
            loop.run_in_executor(None, analyze_order_flow, prices, highs, lows, vol_data),
            loop.run_in_executor(None, analyze_crypto_intel, ticker or "", returns, vol_data, current_price),
            return_exceptions=True,
        )

        ultra_names = ["confluence_tiers", "order_flow", "crypto_intel"]
        for name, result in zip(ultra_names, phase_g):
            if isinstance(result, Exception):
                results[name] = {"error": str(result)}
            else:
                results[name] = result

    # ---- Layer 16: Dashboard Assembly ----
    await _report(16, "Assembling dashboard...")
    elapsed = time.time() - start
    results["dashboard"] = _assemble_dashboard(results, current_price, elapsed, tier)

    return results


def _validate_data(
    returns: np.ndarray,
    current_price: float,
    volume: np.ndarray | None,
) -> dict:
    """Layer 1: Data & Structural Integrity validation."""
    issues = []

    if len(returns) < 20:
        return {"error": "Insufficient data: need >= 20 daily returns.", "valid": False}

    if current_price <= 0:
        issues.append("Invalid current price")

    # Check for NaN/Inf
    nan_count = int(np.sum(np.isnan(returns)))
    inf_count = int(np.sum(np.isinf(returns)))
    if nan_count > 0:
        issues.append(f"{nan_count} NaN values in returns")
    if inf_count > 0:
        issues.append(f"{inf_count} Inf values in returns")

    # Check for suspicious returns (> 50% daily)
    extreme = int(np.sum(np.abs(returns) > 0.5))
    if extreme > 0:
        issues.append(f"{extreme} extreme daily returns (>50%)")

    return {
        "valid": len(issues) == 0 or all("extreme" in i for i in issues),
        "n_observations": len(returns),
        "date_range_days": len(returns),
        "issues": issues,
        "stats": {
            "mean_daily_return": round(float(np.mean(returns)) * 100, 4),
            "daily_vol": round(float(np.std(returns)) * 100, 4),
            "annual_vol": round(float(np.std(returns) * np.sqrt(252)) * 100, 2),
            "has_volume": volume is not None,
        },
    }


def _returns_to_prices(returns: np.ndarray, current_price: float) -> np.ndarray:
    """Convert returns to price series ending at current_price."""
    cum_returns = np.cumprod(1 + returns[::-1])[::-1]
    prices = current_price / cum_returns * cum_returns[-1]
    return prices


def _assemble_dashboard(results: dict, current_price: float, elapsed: float, tier: str = "STANDARD") -> dict:
    """Layer 16: Assemble final dashboard summary."""
    regime = results.get("regime_detection", {})
    ml = results.get("ml_meta_model", {})
    scenario = results.get("scenario_triangle", {})
    heston = results.get("heston", {})
    drift = results.get("model_drift", {})
    stress = results.get("stress_test", {})
    squeeze = results.get("squeeze_sim", {})
    evt = results.get("evt", {})

    # Composite verdict from ML + regime
    blended = ml.get("blended_probability", 0.5)
    if blended > 0.65:
        verdict = "STRONG BUY"
        verdict_score = round(blended * 100, 0)
    elif blended > 0.55:
        verdict = "BUY"
        verdict_score = round(blended * 100, 0)
    elif blended > 0.45:
        verdict = "HOLD"
        verdict_score = round(blended * 100, 0)
    elif blended > 0.35:
        verdict = "SELL"
        verdict_score = round(blended * 100, 0)
    else:
        verdict = "STRONG SELL"
        verdict_score = round(blended * 100, 0)

    return {
        "verdict": verdict,
        "verdict_score": verdict_score,
        "current_price": current_price,
        "regime": regime.get("composite_state", "Unknown"),
        "blended_probability": round(blended, 4),
        "model_confidence": drift.get("overall_confidence", 0.5),
        "confidence_tier": drift.get("confidence_tier", "Medium"),
        "expected_return_pct": scenario.get("expected_return_pct", 0.0),
        "risk_reward": scenario.get("risk_reward_ratio", 1.0),
        "worst_case_loss": stress.get("summary", {}).get("worst_case_loss_pct", 0),
        "squeeze_risk": squeeze.get("squeeze_instability_index", 0),
        "tail_risk_99": evt.get("crisis_adjusted_var_99", 0),
        "n_flags": drift.get("n_flags", 0),
        "compute_time_seconds": round(elapsed, 2),
        "layers_complete": sum(1 for v in results.values() if "error" not in v),
        "layers_total": 16,
        "tier": tier,
    }
