"""
AnalysisAgent — Orchestrates data collection → 16-layer analysis → AI synthesis.

Called when a user enters just a ticker (e.g., "AAPL <GO>").
"""
from __future__ import annotations

import asyncio
import json
import logging
import numpy as np
from typing import Any, Callable

from agent.llm_client import LLMClient
from agent.prompt_templates import (
    SINGLE_TICKER_SYSTEM,
    SINGLE_TICKER_USER,
    TEMPLATE_SYNTHESIS,
    GAMMA_REVIEW_SYSTEM,
    GAMMA_REVIEW_USER,
)
from analytics.layer_orchestrator import run_all_layers

logger = logging.getLogger(__name__)


class AnalysisAgent:
    """Full 16-layer analysis pipeline with dual AI synthesis."""

    def __init__(self):
        self.llm = LLMClient()

    async def full_analysis(
        self,
        ticker: str,
        collected_data: dict | None = None,
        progress_callback: Callable[[int, str], Any] | None = None,
        tier: str = "STANDARD",
    ) -> dict:
        """
        Run complete analysis for a ticker.

        Args:
            ticker: Stock ticker symbol.
            collected_data: Pre-collected data from existing commands
                            (DES, FA, GP, etc.) or None for demo mode.
            progress_callback: Async callback(layer, msg) for SSE streaming.

        Returns:
            Full analysis result dict ready for frontend rendering.
        """
        # ---- Step 1: Extract price data from collected data ----
        returns, current_price, volume = _extract_price_data(collected_data)

        # ---- Step 2: Run 16-layer quantitative analysis ----
        if progress_callback:
            await progress_callback(0, f"Starting 16-layer analysis for {ticker}...")

        layer_results = await run_all_layers(
            returns=returns,
            current_price=current_price,
            volume=volume,
            options_data=collected_data.get("options") if collected_data else None,
            progress_callback=progress_callback,
            tier=tier,
            ticker=ticker,
        )

        # ---- Step 3: Build LLM summaries from layer results ----
        summaries = _build_summaries(layer_results, collected_data)

        # ---- Step 4: Tri-Analyst AI synthesis ----
        if progress_callback:
            await progress_callback(16, "Running tri-analyst AI analysis...")

        system_prompt = SINGLE_TICKER_SYSTEM.format(ticker=ticker)
        user_prompt = SINGLE_TICKER_USER.format(
            ticker=ticker,
            current_price=current_price,
            **summaries,
        )

        # Build summaries text block for Gamma's raw-data context
        summaries_text = "\n\n".join(
            f"=== {k.upper().replace('_', ' ')} ===\n{v}"
            for k, v in summaries.items()
        )

        ai_result = await self.llm.tri_analyze(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            gamma_system=GAMMA_REVIEW_SYSTEM.format(ticker=ticker),
            gamma_user_template=GAMMA_REVIEW_USER,
            summaries_text=summaries_text,
            ticker=ticker,
            current_price=current_price,
        )

        # ---- Step 5: Hybrid fallback — fill missing analysts with synthetic ----
        if ai_result["mode"] == "template":
            # No LLMs available at all → full synthetic
            ai_result = _build_synthetic_analysts(
                ticker, current_price, layer_results,
            )
            ai_result["template_text"] = _build_template_synthesis(
                ticker, current_price, layer_results,
            )
        elif ai_result["mode"] in ("dual", "single"):
            # Partial LLM success → fill in missing analysts with synthetic
            ai_result = _hybrid_fill(
                ai_result, ticker, current_price, layer_results,
            )

        # ---- Step 6: Assemble final result ----
        dashboard = layer_results.get("dashboard", {})

        return {
            "ticker": ticker,
            "current_price": current_price,
            "layer_results": layer_results,
            "ai_synthesis": ai_result,
            "dashboard": dashboard,
            "collected_data_summary": _summarize_collected(collected_data),
        }


def _extract_price_data(collected_data: dict | None) -> tuple[np.ndarray, float, np.ndarray | None]:
    """Extract returns, current price, and volume from collected data."""
    if collected_data and "ohlcv" in collected_data:
        ohlcv = collected_data["ohlcv"]
        closes = np.array([d["close"] for d in ohlcv], dtype=float)
        volumes = np.array([d.get("volume", 0) for d in ohlcv], dtype=float)
        returns = np.diff(closes) / closes[:-1]
        current_price = float(closes[-1])
        return returns, current_price, volumes[1:]

    # Demo fallback: generate synthetic data
    rng = np.random.default_rng(seed=42)
    current_price = 189.84
    n_days = 252
    daily_returns = rng.normal(0.0004, 0.015, n_days)
    volume = rng.uniform(40_000_000, 120_000_000, n_days)
    return daily_returns, current_price, volume


def _build_summaries(layer_results: dict, collected_data: dict | None) -> dict:
    """Build text summaries of each layer group for LLM prompt."""
    regime = layer_results.get("regime_detection", {})
    macro = layer_results.get("macro_factors", {})
    heston = layer_results.get("heston", {})
    local_vol = layer_results.get("local_vol", {})
    evt = layer_results.get("evt", {})
    squeeze = layer_results.get("squeeze_sim", {})
    reflexivity = layer_results.get("reflexivity", {})
    ml = layer_results.get("ml_meta_model", {})
    scenario = layer_results.get("scenario_triangle", {})
    stress = layer_results.get("stress_test", {})
    drift = layer_results.get("model_drift", {})

    macro_regime = f"Regime: {regime.get('composite_state', 'N/A')} (score: {regime.get('composite_score', 'N/A')})\n"
    macro_regime += f"Hurst: {regime.get('hurst_exponent', 'N/A')} ({regime.get('trend_persistence', 'N/A')})\n"
    macro_regime += f"Factor Betas: {json.dumps(macro.get('factor_betas', {}))}\n"
    macro_regime += f"Factor R²: {macro.get('r_squared', 'N/A')}"

    vol_summary = f"Heston Params: kappa={heston.get('params', {}).get('kappa', 'N/A')}, "
    vol_summary += f"theta={heston.get('params', {}).get('theta', 'N/A')}, "
    vol_summary += f"xi={heston.get('params', {}).get('xi', 'N/A')}, "
    vol_summary += f"rho={heston.get('params', {}).get('rho', 'N/A')}\n"
    sim = heston.get("simulation", {})
    vol_summary += f"30d Forecast: median=${sim.get('median_price', 'N/A')}, "
    vol_summary += f"5th=${sim.get('5th_percentile', 'N/A')}, 95th=${sim.get('95th_percentile', 'N/A')}\n"
    vol_summary += f"Local Vol Surface Divergence: {local_vol.get('surface_divergence_score', 'N/A')}\n"
    vol_summary += f"ATM IV: {local_vol.get('atm_implied_vol', 'N/A')}"

    tail = f"99% VaR: {evt.get('tail_var_99', 'N/A')}\n"
    tail += f"Crisis-Adjusted 99% VaR: {evt.get('crisis_adjusted_var_99', 'N/A')}\n"
    tail += f"Cascade Multiplier: {evt.get('cascade_multiplier', 'N/A')}\n"
    tail += f"GPD Shape: {evt.get('gpd_params', {}).get('shape', 'N/A')}"

    sq = f"Squeeze Instability: {squeeze.get('squeeze_instability_index', 'N/A')}/100\n"
    sq += f"Forced Buy Probability: {squeeze.get('forced_buy_probability', 'N/A')}\n"
    sq += f"Reflexivity Risk: {reflexivity.get('reflexivity_risk_level', 'N/A')} "
    sq += f"(score: {reflexivity.get('reflexivity_score', 'N/A')})\n"
    sq += f"Active Feedback Loops: {reflexivity.get('n_active_loops', 0)}"

    ml_s = f"ML Up Probability (30d): {ml.get('ml_up_probability_30d', 'N/A')}\n"
    ml_s += f"Stochastic Up Prob: {ml.get('stochastic_up_probability', 'N/A')}\n"
    ml_s += f"Blended Probability: {ml.get('blended_probability', 'N/A')}\n"
    ml_s += f"Signal: {ml.get('signal', 'N/A')}\n"
    ml_s += f"Model: {ml.get('model_type', 'N/A')}"

    sc = scenario.get("scenarios", {})
    best = sc.get("best", {})
    base = sc.get("base", {})
    worst = sc.get("worst", {})
    scenario_s = f"Best: ${best.get('price', 'N/A')} ({best.get('return_pct', 'N/A')}%, prob={best.get('probability', 'N/A')})\n"
    scenario_s += f"Base: ${base.get('price', 'N/A')} ({base.get('return_pct', 'N/A')}%, prob={base.get('probability', 'N/A')})\n"
    scenario_s += f"Worst: ${worst.get('price', 'N/A')} ({worst.get('return_pct', 'N/A')}%, prob={worst.get('probability', 'N/A')})\n"
    scenario_s += f"Expected Value: ${scenario.get('expected_value', 'N/A')}\n"
    scenario_s += f"Risk/Reward: {scenario.get('risk_reward_ratio', 'N/A')}"

    stress_s = ""
    for name, res in stress.get("scenarios", {}).items():
        stress_s += f"{name}: {res.get('stock_shock_pct', 'N/A')}% ({res.get('severity', 'N/A')})\n"
    summary_s = stress.get("summary", {})
    stress_s += f"Worst Case: {summary_s.get('worst_case_scenario', 'N/A')} ({summary_s.get('worst_case_loss_pct', 'N/A')}%)"

    conf = f"Overall Confidence: {drift.get('overall_confidence', 'N/A')}\n"
    conf += f"Tier: {drift.get('confidence_tier', 'N/A')}\n"
    conf += f"Flags: {', '.join(drift.get('flags', [])) or 'None'}"

    return {
        "macro_regime_summary": macro_regime,
        "vol_summary": vol_summary,
        "tail_risk_summary": tail,
        "squeeze_summary": sq,
        "ml_summary": ml_s,
        "scenario_summary": scenario_s,
        "stress_summary": stress_s,
        "insider_summary": collected_data.get("insider_summary", "No insider data available.") if collected_data else "No insider data available.",
        "pattern_summary": collected_data.get("pattern_summary", "No pattern data available.") if collected_data else "No pattern data available.",
        "confidence_summary": conf,
        # New comprehensive data sections
        "financial_summary": collected_data.get("financial_summary", "No financial data available.") if collected_data else "No financial data available.",
        "analyst_summary": collected_data.get("analyst_summary", "No analyst data available.") if collected_data else "No analyst data available.",
        "peer_summary": collected_data.get("peer_summary", "No peer data available.") if collected_data else "No peer data available.",
        "earnings_summary": collected_data.get("earnings_summary", "No earnings data available.") if collected_data else "No earnings data available.",
    }


def _build_template_synthesis(ticker: str, price: float, results: dict) -> str:
    """Build template-based synthesis when no LLM is available."""
    dashboard = results.get("dashboard", {})
    scenario = results.get("scenario_triangle", {})
    ml = results.get("ml_meta_model", {})
    regime = results.get("regime_detection", {})
    heston = results.get("heston", {})
    evt = results.get("evt", {})
    squeeze = results.get("squeeze_sim", {})
    reflexivity = results.get("reflexivity", {})
    drift = results.get("model_drift", {})

    sc = scenario.get("scenarios", {})
    best = sc.get("best", {})
    base = sc.get("base", {})
    worst = sc.get("worst", {})
    sim = heston.get("simulation", {})

    blended = ml.get("blended_probability", 0.5)
    summary = f"{ticker} shows a {ml.get('signal', 'Neutral')} outlook based on "
    summary += f"a blended probability of {round(blended * 100, 1)}% upside over 30 days. "
    summary += f"The regime is {regime.get('composite_state', 'Unknown')} with "
    summary += f"Hurst exponent of {regime.get('hurst_exponent', 'N/A')} "
    summary += f"({regime.get('trend_persistence', 'Unknown')} behavior)."

    return TEMPLATE_SYNTHESIS.format(
        ticker=ticker,
        verdict=dashboard.get("verdict", "HOLD"),
        confidence=round(drift.get("overall_confidence", 0.5) * 100),
        price_low=sim.get("25th_percentile", round(price * 0.95, 2)),
        price_high=sim.get("75th_percentile", round(price * 1.05, 2)),
        summary=summary,
        macro_regime=regime.get("composite_state", "N/A"),
        liquidity_state=regime.get("composite_state", "N/A"),
        forecast_median=sim.get("median_price", round(price, 2)),
        forecast_5th=sim.get("5th_percentile", round(price * 0.88, 2)),
        forecast_95th=sim.get("95th_percentile", round(price * 1.12, 2)),
        crisis_tail=round(evt.get("crisis_adjusted_var_99", -5) * 100 if isinstance(evt.get("crisis_adjusted_var_99"), (int, float)) else -5, 1),
        ml_prob=round(ml.get("ml_up_probability_30d", 0.5) * 100, 1),
        blended_prob=round(blended * 100, 1),
        squeeze_index=squeeze.get("squeeze_instability_index", 0),
        reflexivity_risk=reflexivity.get("reflexivity_risk_level", "N/A"),
        model_confidence=round(drift.get("overall_confidence", 0.5) * 100),
        best_prob=round(best.get("probability", 0.25) * 100),
        best_price=best.get("price", round(price * 1.1, 2)),
        best_return=best.get("return_pct", 10),
        base_prob=round(base.get("probability", 0.5) * 100),
        base_price=base.get("price", round(price * 1.02, 2)),
        base_return=base.get("return_pct", 2),
        worst_prob=round(worst.get("probability", 0.25) * 100),
        worst_price=worst.get("price", round(price * 0.9, 2)),
        worst_return=worst.get("return_pct", -10),
    )


def _build_synthetic_analysts(ticker: str, price: float, results: dict) -> dict:
    """Build synthetic tri-analyst reports from ALL quantitative layer data (no LLM needed).

    All 16+ layers feed into both Alpha and Beta. Analyst Gamma reviews both.
    """
    # ── Extract ALL layer data ──
    ml = results.get("ml_meta_model", {})
    regime = results.get("regime_detection", {})
    heston = results.get("heston", {})
    evt = results.get("evt", {})
    squeeze = results.get("squeeze_sim", {})
    reflexivity = results.get("reflexivity", {})
    catalyst = results.get("catalyst_tree", {})
    scenario = results.get("scenario_triangle", {})
    stress = results.get("stress_test", {})
    drift = results.get("model_drift", {})
    corr = results.get("correlation_dynamics", {})
    dashboard = results.get("dashboard", {})
    macro = results.get("macro_factors", {})
    local_vol = results.get("local_vol", {})
    portfolio = results.get("portfolio_opt", {})
    # Pro modules
    liquidity = results.get("liquidity_ev", {})
    ensemble = results.get("ensemble_forecast", {})
    sector_rot = results.get("sector_rotation", {})
    # Ultra modules
    confluence = results.get("confluence_tiers", {})
    order_flow = results.get("order_flow", {})
    crypto = results.get("crypto_intel", {})

    sc = scenario.get("scenarios", {})
    best = sc.get("best", {})
    worst = sc.get("worst", {})
    base = sc.get("base", {})
    sim = heston.get("simulation", {})

    # ── Common extracted values ──
    blended = ml.get("blended_probability", 0.5)
    hurst = regime.get("hurst_exponent", 0.5)
    composite_state = regime.get("composite_state", "Unknown")
    squeeze_idx = squeeze.get("squeeze_instability_index", 30)
    crisis_var = evt.get("crisis_adjusted_var_99", -0.03)
    reflexivity_risk = reflexivity.get("reflexivity_risk_level", "Low")
    catalyst_upside = catalyst.get("upside_probability", 0.5)
    model_conf = drift.get("overall_confidence", 0.5)
    n_flags = drift.get("n_flags", 0)
    worst_loss = stress.get("summary", {}).get("worst_case_loss_pct", -10)
    median_price = sim.get("median_price", price)
    p5 = sim.get("5th_percentile", price * 0.88)
    p95 = sim.get("95th_percentile", price * 1.12)
    factor_r2 = macro.get("r_squared", 0)
    factor_betas = macro.get("factor_betas", {})
    surface_div = local_vol.get("surface_divergence_score", 0)
    atm_iv = local_vol.get("atm_implied_vol", 0)
    liq_score = liquidity.get("liquidity_score", 0)
    ensemble_cons = ensemble.get("consensus_probability", 0)
    sector_mom = sector_rot.get("momentum_score", 0)
    conf_signal = confluence.get("signal", "N/A")
    conf_long = confluence.get("long_trend", {})
    flow_imbalance = order_flow.get("order_flow_imbalance", 0)
    corr_decorr = corr.get("decorrelation_detected", False)
    rolling_betas = corr.get("rolling_betas", [])
    mean_beta = corr.get("mean_beta", 1.0)
    shap_vals = ml.get("shap_analysis", {}).get("shap_values", {})

    score_to_verdict = {5: "STRONG BUY", 4: "BUY", 3: "HOLD", 2: "SELL", 1: "STRONG SELL"}

    # ════════════════════════════════════════════════════
    # ── Analyst Alpha: Momentum & Growth (ALL data) ──
    # ════════════════════════════════════════════════════
    alpha_score = 3  # Start at HOLD
    if blended > 0.65:
        alpha_score = 5
    elif blended > 0.55:
        alpha_score = 4
    elif blended > 0.45:
        alpha_score = 3
    elif blended > 0.35:
        alpha_score = 2
    else:
        alpha_score = 1

    # Adjustments from ALL layers
    if composite_state in ("bullish", "Bullish") and hurst > 0.55:
        alpha_score = min(5, alpha_score + 1)
    if catalyst_upside > 0.6:
        alpha_score = min(5, alpha_score + 1)
    # Pro: ensemble consensus boost
    if ensemble_cons > 0.6:
        alpha_score = min(5, alpha_score + 1)
    # Ultra: order flow bullish boost
    if flow_imbalance > 0.3:
        alpha_score = min(5, alpha_score + 1)
    # Penalize for vol surface divergence (options market disagrees)
    if surface_div > 0.5:
        alpha_score = max(1, alpha_score - 1)
    # Penalize for decorrelation (breakdown in normal correlations)
    if corr_decorr:
        alpha_score = max(1, alpha_score - 1)

    alpha_score = min(5, max(1, alpha_score))
    alpha_verdict = score_to_verdict.get(alpha_score, "HOLD")
    alpha_conf = int(np.clip(blended * 100 + (hurst - 0.5) * 20, 25, 92))

    trend_desc = "persistent trending" if hurst > 0.55 else "mean-reverting" if hurst < 0.45 else "random walk"
    best_ret = best.get("return_pct", 10)
    best_prob = best.get("probability", 0.25)
    mkt_beta = factor_betas.get("market", factor_betas.get("SPY", 1.0))

    # Build comprehensive Alpha text referencing ALL layers
    alpha_text = (
        f"{ticker} at ${price:.2f} — MOMENTUM ASSESSMENT:\n"
        f"Blended upside probability: {blended*100:.1f}% → "
        f"{'strong momentum' if blended > 0.6 else 'moderate positioning' if blended > 0.45 else 'bearish pressure'}. "
        f"Regime: {composite_state} | Hurst: {hurst:.3f} ({trend_desc}). "
        f"Monte Carlo 30d median: ${median_price:.2f} (90% CI: ${p5:.2f}–${p95:.2f}). "
        f"Catalyst upside probability: {catalyst_upside*100:.0f}% | "
        f"Best-case: ${best.get('price', price*1.1):.2f} ({best_ret:+.1f}%, p={best_prob*100:.0f}%).\n"
        f"Macro exposure: Market β={mkt_beta:.2f}, R²={factor_r2:.2f} — "
        f"{'high systematic risk' if factor_r2 > 0.7 else 'moderate factor exposure' if factor_r2 > 0.4 else 'idiosyncratic driver'}. "
        f"Vol surface divergence: {surface_div:.2f} | ATM IV: {atm_iv:.1%}. "
        f"Correlation regime: {'DECORRELATION DETECTED — breakdown in normal relationships' if corr_decorr else 'stable correlation structure'}. "
        f"Market beta drift: mean={mean_beta:.2f}."
    )
    # Append Pro/Ultra data if available
    pro_ultra_lines = []
    if liq_score:
        pro_ultra_lines.append(f"Liquidity score: {liq_score}/100")
    if ensemble_cons:
        pro_ultra_lines.append(f"Ensemble forecast consensus: {ensemble_cons*100:.1f}%")
    if sector_mom:
        pro_ultra_lines.append(f"Sector rotation momentum: {sector_mom:.1f}")
    if conf_signal and conf_signal != "N/A":
        pro_ultra_lines.append(f"Confluence signal: {conf_signal}")
    if flow_imbalance:
        flow_dir = "bullish" if flow_imbalance > 0.1 else "bearish" if flow_imbalance < -0.1 else "neutral"
        pro_ultra_lines.append(f"Order flow: {flow_imbalance:+.2f} ({flow_dir})")
    if shap_vals:
        top_shap = sorted(shap_vals.items(), key=lambda x: abs(x[1]), reverse=True)[:3]
        shap_str = ", ".join(f"{k}={v:+.3f}" for k, v in top_shap)
        pro_ultra_lines.append(f"Top SHAP drivers: {shap_str}")
    if pro_ultra_lines:
        alpha_text += "\n" + " | ".join(pro_ultra_lines) + "."
    alpha_text += (
        f"\nML signal: {ml.get('signal', 'Neutral')} | "
        f"Model confidence: {model_conf*100:.0f}/100."
    )

    # ════════════════════════════════════════════════════
    # ── Analyst Beta: Risk & Volatility (ALL data) ──
    # ════════════════════════════════════════════════════
    beta_score = 3  # Start at HOLD
    # Downgrade for high tail risk
    if isinstance(crisis_var, (int, float)) and crisis_var < -0.04:
        beta_score -= 1
    if isinstance(crisis_var, (int, float)) and crisis_var < -0.06:
        beta_score -= 1
    # Downgrade for squeeze instability
    if squeeze_idx > 60:
        beta_score -= 1
    # Downgrade for many model flags
    if n_flags >= 3:
        beta_score -= 1
    # Downgrade for high reflexivity risk
    if reflexivity_risk in ("High", "Very High", "Extreme"):
        beta_score -= 1
    # Downgrade for high factor R² (too correlated to market — systematic risk)
    if factor_r2 > 0.75:
        beta_score -= 1
    # Downgrade for vol surface divergence
    if surface_div > 0.6:
        beta_score -= 1
    # Downgrade for correlation spike / contagion
    if corr_decorr:
        beta_score -= 1
    # Upgrade if stress/risk is contained
    if isinstance(worst_loss, (int, float)) and worst_loss > -8 and squeeze_idx < 30:
        beta_score += 1
    # Pro: boost if liquidity is strong
    if liq_score > 70:
        beta_score += 1

    beta_score = min(5, max(1, beta_score))
    beta_verdict = score_to_verdict.get(beta_score, "HOLD")
    beta_conf = int(np.clip(70 - squeeze_idx * 0.3 - n_flags * 8, 25, 90))

    crisis_var_pct = crisis_var * 100 if isinstance(crisis_var, (int, float)) else -5
    worst_ret = worst.get("return_pct", -10)
    worst_prob = worst.get("probability", 0.25)
    worst_scenario_name = stress.get("summary", {}).get("worst_case_scenario", "Unknown")

    beta_text = (
        f"{ticker} — RISK ASSESSMENT:\n"
        f"99% crisis-adjusted VaR: {crisis_var_pct:.1f}% → "
        f"{'ELEVATED' if crisis_var_pct < -4 else 'moderate' if crisis_var_pct < -2.5 else 'contained'} tail risk. "
        f"Squeeze instability: {squeeze_idx}/100 — "
        f"{'WARNING: HIGH SQUEEZE RISK' if squeeze_idx > 60 else 'within acceptable bounds'}. "
        f"Reflexivity: {reflexivity_risk} ({reflexivity.get('n_active_loops', 0)} active feedback loops). "
        f"Stress worst-case ({worst_scenario_name}): {worst_loss:.1f}% drawdown.\n"
        f"Scenario worst: ${worst.get('price', price*0.9):.2f} ({worst_ret:+.1f}%, p={worst_prob*100:.0f}%). "
        f"Systematic risk: R²={factor_r2:.2f}, Market β={mkt_beta:.2f} — "
        f"{'HIGH systematic exposure, vulnerable to broad selloffs' if factor_r2 > 0.7 else 'moderate systematic risk' if factor_r2 > 0.4 else 'low systematic risk, idiosyncratic'}. "
        f"Vol surface: divergence={surface_div:.2f}, ATM IV={atm_iv:.1%} — "
        f"{'options market signaling stress' if surface_div > 0.5 else 'options pricing consistent'}. "
        f"Correlation: {'CONTAGION RISK — decorrelation detected, regime breakdown' if corr_decorr else 'stable, no contagion signal'}."
    )
    # Append Pro/Ultra risk data
    risk_lines = []
    if liq_score:
        liq_risk = "LOW LIQUIDITY WARNING" if liq_score < 30 else "adequate liquidity" if liq_score < 60 else "strong liquidity"
        risk_lines.append(f"Liquidity: {liq_score}/100 ({liq_risk})")
    if sector_rot.get("vulnerability_score"):
        risk_lines.append(f"Sector vulnerability: {sector_rot['vulnerability_score']:.1f}")
    if confluence.get("risk_flags"):
        risk_lines.append(f"Confluence risk flags: {', '.join(confluence['risk_flags'][:3])}")
    if flow_imbalance:
        toxicity = "toxic selling pressure" if flow_imbalance < -0.4 else "mild selling" if flow_imbalance < -0.1 else "balanced"
        risk_lines.append(f"Flow toxicity: {flow_imbalance:+.2f} ({toxicity})")
    if risk_lines:
        beta_text += "\n" + " | ".join(risk_lines) + "."
    beta_text += (
        f"\nModel drift: {n_flags} flag(s), tier: {drift.get('confidence_tier', 'Medium')}. "
        f"{'CAUTION: Multiple risk factors converging.' if (squeeze_idx > 50 and n_flags >= 2) else 'Risk factors within manageable parameters.'}"
    )

    # ════════════════════════════════════════════════════
    # ── Analyst Gamma: Senior Review & Synthesis ──
    # ════════════════════════════════════════════════════
    gamma = _build_third_analyst(
        {"verdict": alpha_verdict, "confidence": alpha_conf, "text": alpha_text, "score": alpha_score},
        {"verdict": beta_verdict, "confidence": beta_conf, "text": beta_text, "score": beta_score},
        ticker, price, results,
    )

    # Agreement level
    spread = abs(alpha_score - beta_score)
    if spread <= 1:
        agreement = "STRONG AGREEMENT"
    elif spread <= 2:
        agreement = "PARTIAL AGREEMENT"
    else:
        agreement = "DIVERGENT"

    return {
        "mode": "synthetic",
        "analysts": [
            {
                "name": "Analyst Alpha — Momentum & Growth",
                "text": alpha_text,
                "verdict": alpha_verdict,
                "confidence": alpha_conf,
                "error": None,
            },
            {
                "name": "Analyst Beta — Risk & Volatility",
                "text": beta_text,
                "verdict": beta_verdict,
                "confidence": beta_conf,
                "error": None,
            },
            gamma,
        ],
        "consensus": {
            "verdict": gamma["verdict"],
            "confidence": gamma["confidence"],
            "agreement": agreement,
            "score_spread": spread,
            "reviewed_by": "Analyst Gamma",
        },
    }


def _build_third_analyst(alpha: dict, beta: dict, ticker: str, price: float, results: dict) -> dict:
    """Analyst Gamma — Senior Review. Reads both analysts + raw data, produces meta-review."""
    score_to_verdict = {5: "STRONG BUY", 4: "BUY", 3: "HOLD", 2: "SELL", 1: "STRONG SELL"}

    a_score = alpha["score"]
    b_score = beta["score"]
    a_conf = alpha["confidence"]
    b_conf = beta["confidence"]

    # ── Cross-validation checks ──
    ml = results.get("ml_meta_model", {})
    regime = results.get("regime_detection", {})
    drift = results.get("model_drift", {})
    squeeze = results.get("squeeze_sim", {})
    evt = results.get("evt", {})

    blended = ml.get("blended_probability", 0.5)
    hurst = regime.get("hurst_exponent", 0.5)
    squeeze_idx = squeeze.get("squeeze_instability_index", 30)
    crisis_var = evt.get("crisis_adjusted_var_99", -0.03)
    model_conf = drift.get("overall_confidence", 0.5)

    flags = []
    # Check if Alpha's optimism is justified by the data
    if a_score >= 4 and blended < 0.5:
        flags.append("Alpha bullish but blended probability below 50% — overoptimistic")
    if a_score >= 4 and hurst < 0.45:
        flags.append("Alpha bullish but Hurst indicates mean-reversion — trend may not persist")
    # Check if Beta's pessimism is justified
    if b_score <= 2 and squeeze_idx < 20 and (isinstance(crisis_var, (int, float)) and crisis_var > -0.03):
        flags.append("Beta bearish but risk metrics are actually contained — overly cautious")
    # Check confidence tier vs analyst spread
    if abs(a_score - b_score) >= 3:
        flags.append(f"Extreme analyst divergence (spread={abs(a_score - b_score)})")

    # ── Gamma scoring: risk-weighted synthesis ──
    # Slight risk bias (55% Beta weight)
    gamma_score_raw = 0.45 * a_score + 0.55 * b_score

    # Risk override: if Beta says SELL or worse, cap Gamma
    risk_override = False
    if b_score <= 2:
        gamma_score_raw = min(gamma_score_raw, b_score + 1)
        risk_override = True

    # Cross-validation adjustment
    if flags and any("overoptimistic" in f for f in flags):
        gamma_score_raw -= 0.5
    if flags and any("overly cautious" in f for f in flags):
        gamma_score_raw += 0.5

    # Model confidence adjustment
    if model_conf < 0.3:
        gamma_score_raw = max(gamma_score_raw, 2.5)  # Low confidence → lean toward HOLD
        gamma_score_raw = min(gamma_score_raw, 3.5)

    gamma_score = min(5, max(1, round(gamma_score_raw)))
    gamma_verdict = score_to_verdict.get(gamma_score, "HOLD")

    # Confidence: weighted by both analysts + model confidence
    gamma_conf = int(np.clip(
        (a_conf * 0.4 + b_conf * 0.4 + model_conf * 100 * 0.2) * (1 - len(flags) * 0.05),
        20, 95
    ))

    # ── Generate review text ──
    spread = abs(a_score - b_score)
    agree_word = "aligned" if spread <= 1 else "moderately divergent" if spread <= 2 else "sharply divergent"

    gamma_text = (
        f"SENIOR REVIEW — {ticker} at ${price:.2f}:\n"
        f"Alpha ({alpha['verdict']}, conf {a_conf}) and Beta ({beta['verdict']}, conf {b_conf}) "
        f"are {agree_word} (spread: {spread}). "
    )

    if spread <= 1:
        gamma_text += (
            f"Both analysts converge on a {alpha['verdict'].lower()} thesis. "
            f"Cross-validation confirms: blended probability {blended*100:.1f}% and "
            f"model confidence {model_conf*100:.0f}% support this consensus. "
        )
    else:
        stronger = "Alpha" if a_conf > b_conf else "Beta"
        gamma_text += (
            f"{stronger} carries higher conviction. "
            f"The divergence stems from momentum signals (blended {blended*100:.1f}%) "
            f"vs risk signals (squeeze {squeeze_idx}/100, VaR {crisis_var*100 if isinstance(crisis_var, (int, float)) else -5:.1f}%). "
        )

    if risk_override:
        gamma_text += "RISK OVERRIDE APPLIED: Beta's risk warnings cap the final rating. "

    if flags:
        gamma_text += f"Cross-validation flags: {'; '.join(flags)}. "

    gamma_text += (
        f"Final assessment: {gamma_verdict} with {gamma_conf}% confidence. "
        f"Model reliability tier: {drift.get('confidence_tier', 'Medium')}."
    )

    return {
        "name": "Analyst Gamma — Senior Review",
        "text": gamma_text,
        "verdict": gamma_verdict,
        "confidence": gamma_conf,
        "error": None,
        "review_notes": {
            "alpha_beta_agreement": "ALIGNED" if spread <= 1 else "DIVERGENT" if spread >= 3 else "MODERATE",
            "risk_override_applied": risk_override,
            "cross_validation_flags": flags,
        },
    }


def _hybrid_fill(
    ai_result: dict,
    ticker: str,
    price: float,
    layer_results: dict,
) -> dict:
    """Fill in missing LLM analysts with synthetic equivalents.

    If some real LLM analysts succeeded but others failed,
    generate synthetic analysts for the failed ones so the
    user ALWAYS sees 3 analyst cards.
    """
    analysts = ai_result.get("analysts", [])
    synthetic = _build_synthetic_analysts(ticker, price, layer_results)
    syn_analysts = synthetic["analysts"]  # [Alpha, Beta, Gamma]

    filled: list[dict] = []

    # Check Alpha (index 0)
    alpha_ok = len(analysts) > 0 and not analysts[0].get("error")
    filled.append(analysts[0] if alpha_ok else syn_analysts[0])

    # Check Beta (index 1)
    beta_ok = len(analysts) > 1 and not analysts[1].get("error")
    filled.append(analysts[1] if beta_ok else syn_analysts[1])

    # Check Gamma (index 2)
    gamma_ok = len(analysts) > 2 and not analysts[2].get("error")
    if gamma_ok:
        filled.append(analysts[2])
    else:
        # Build synthetic Gamma from whatever Alpha/Beta we have (real or synthetic)
        score_map = {"STRONG BUY": 5, "BUY": 4, "HOLD": 3, "SELL": 2, "STRONG SELL": 1}
        a_data = {
            "verdict": filled[0]["verdict"],
            "confidence": filled[0]["confidence"],
            "text": filled[0]["text"],
            "score": score_map.get(filled[0].get("verdict", "HOLD"), 3),
        }
        b_data = {
            "verdict": filled[1]["verdict"],
            "confidence": filled[1]["confidence"],
            "text": filled[1]["text"],
            "score": score_map.get(filled[1].get("verdict", "HOLD"), 3),
        }
        gamma = _build_third_analyst(a_data, b_data, ticker, price, layer_results)
        filled.append(gamma)

    # Recompute consensus from filled analysts
    gamma_a = filled[2]
    spread = abs(
        score_map.get(filled[0].get("verdict", "HOLD"), 3)
        - score_map.get(filled[1].get("verdict", "HOLD"), 3)
    )
    if spread <= 1:
        agreement = "STRONG AGREEMENT"
    elif spread <= 2:
        agreement = "PARTIAL AGREEMENT"
    else:
        agreement = "DIVERGENT"

    return {
        "mode": ai_result["mode"],
        "analysts": filled,
        "consensus": {
            "verdict": gamma_a["verdict"],
            "confidence": gamma_a["confidence"],
            "agreement": agreement,
            "score_spread": spread,
            "reviewed_by": gamma_a.get("name", "Analyst Gamma"),
        },
    }


def _summarize_collected(collected_data: dict | None) -> dict:
    """Summarize what data was collected."""
    if not collected_data:
        return {"mode": "demo", "sources": []}
    return {
        "mode": "live" if "ohlcv" in collected_data else "demo",
        "sources": list(collected_data.keys()),
    }
