"""
Cross-Panel Comparator — Compares tickers across multiple panels.

When the user types COMPARE, this gathers cached analysis results
from all active panels and produces a side-by-side comparison
with rankings and allocation suggestions.
"""
from __future__ import annotations

import json
import numpy as np

from agent.llm_client import LLMClient
from agent.prompt_templates import (
    CROSS_PANEL_SYSTEM,
    CROSS_PANEL_USER,
    GAMMA_CROSS_PANEL_SYSTEM,
    GAMMA_CROSS_PANEL_USER,
)


class CrossPanelComparator:
    """Compare multiple tickers using cached analysis results."""

    def __init__(self):
        self.llm = LLMClient()

    async def compare(self, analyses: dict[str, dict]) -> dict:
        """
        Compare multiple ticker analyses.

        Args:
            analyses: Dict mapping ticker -> full analysis result.

        Returns:
            Comparison result with rankings, metrics matrix, allocation.
        """
        tickers = list(analyses.keys())
        n = len(tickers)

        if n < 2:
            return {"error": "Need at least 2 tickers to compare. Load tickers in multiple panels first."}

        # ---- Build metrics matrix ----
        metrics_matrix = {}
        composite_scores = {}

        for ticker, analysis in analyses.items():
            layers = analysis.get("layer_results", {})
            dashboard = layers.get("dashboard", {})
            regime = layers.get("regime_detection", {})
            ml = layers.get("ml_meta_model", {})
            heston = layers.get("heston", {})
            scenario = layers.get("scenario_triangle", {})
            squeeze = layers.get("squeeze_sim", {})
            stress = layers.get("stress_test", {})
            evt = layers.get("evt", {})

            sim = heston.get("simulation", {})
            blended = ml.get("blended_probability", 0.5)

            metrics = {
                "blended_probability": round(blended * 100, 1),
                "regime": regime.get("composite_state", "N/A"),
                "regime_score": regime.get("composite_score", 2.5),
                "hurst": regime.get("hurst_exponent", 0.5),
                "ml_signal": ml.get("signal", "Neutral"),
                "median_price": sim.get("median_price", 0),
                "expected_return": scenario.get("expected_return_pct", 0),
                "risk_reward": scenario.get("risk_reward_ratio", 1.0),
                "squeeze_risk": squeeze.get("squeeze_instability_index", 0),
                "worst_case_loss": stress.get("summary", {}).get("worst_case_loss_pct", 0),
                "tail_risk_99": evt.get("crisis_adjusted_var_99", 0),
                "model_confidence": dashboard.get("model_confidence", 0.5),
                "verdict": dashboard.get("verdict", "HOLD"),
            }
            metrics_matrix[ticker] = metrics

            # Composite ranking score
            composite = (
                0.25 * blended
                + 0.15 * (scenario.get("expected_return_pct", 0) / 100 + 0.5)
                + 0.15 * min(scenario.get("risk_reward_ratio", 1.0) / 5, 1.0)
                + 0.10 * (1 - squeeze.get("squeeze_instability_index", 50) / 100)
                + 0.10 * regime.get("composite_score", 2.5) / 4
                + 0.10 * dashboard.get("model_confidence", 0.5)
                + 0.15 * (regime.get("hurst_exponent", 0.5))
            )
            composite_scores[ticker] = round(float(np.clip(composite * 100, 0, 100)), 1)

        # ---- Rankings ----
        ranked = sorted(composite_scores.items(), key=lambda x: x[1], reverse=True)
        rankings = [{"rank": i + 1, "ticker": t, "composite_score": s} for i, (t, s) in enumerate(ranked)]

        # ---- Allocation weights (proportional to composite) ----
        total_score = sum(composite_scores.values())
        if total_score > 0:
            allocation = {
                t: round(s / total_score * 100, 1)
                for t, s in composite_scores.items()
            }
        else:
            allocation = {t: round(100 / n, 1) for t in tickers}

        # ---- AI comparison (if LLM available, else synthetic) ----
        ai_comparison = None
        has_llm = self.llm.alpha or self.llm.beta
        if has_llm:
            comparison_text = json.dumps(metrics_matrix, indent=2)
            system = CROSS_PANEL_SYSTEM.format(n=n)
            user = CROSS_PANEL_USER.format(
                tickers=", ".join(tickers),
                comparison_data=comparison_text,
            )
            try:
                ai_comparison = await self.llm.tri_analyze(
                    system_prompt=system,
                    user_prompt=user,
                    gamma_system=GAMMA_CROSS_PANEL_SYSTEM.format(n=n),
                    gamma_user_template=GAMMA_CROSS_PANEL_USER,
                    summaries_text=comparison_text,
                    ticker=", ".join(tickers),
                    current_price=0,
                )
                if ai_comparison.get("mode") == "template":
                    ai_comparison = None
            except Exception:
                ai_comparison = None

        # Synthetic fallback with 3 analysts when no LLM
        if ai_comparison is None:
            ai_comparison = _build_synthetic_comparison(
                analyses, metrics_matrix, rankings, composite_scores, allocation,
            )

        return {
            "tickers": tickers,
            "metrics_matrix": metrics_matrix,
            "composite_scores": composite_scores,
            "rankings": rankings,
            "most_bullish": ranked[0][0] if ranked else None,
            "allocation": allocation,
            "ai_comparison": ai_comparison,
        }


def _build_synthetic_comparison(
    analyses: dict[str, dict],
    metrics_matrix: dict,
    rankings: list,
    composite_scores: dict,
    allocation: dict,
) -> dict:
    """Build synthetic tri-analyst cross-ticker comparison (no LLM needed)."""
    tickers = list(analyses.keys())
    n = len(tickers)

    # ── Gather per-ticker data for comparison ──
    ticker_data = {}
    for ticker, analysis in analyses.items():
        layers = analysis.get("layer_results", {})
        m = metrics_matrix.get(ticker, {})
        ticker_data[ticker] = {
            "blended": m.get("blended_probability", 50),
            "regime": m.get("regime", "N/A"),
            "hurst": m.get("hurst", 0.5),
            "squeeze": m.get("squeeze_risk", 0),
            "worst_loss": m.get("worst_case_loss", 0),
            "tail_risk": m.get("tail_risk_99", 0),
            "risk_reward": m.get("risk_reward", 1.0),
            "expected_return": m.get("expected_return", 0),
            "signal": m.get("ml_signal", "Neutral"),
            "confidence": m.get("model_confidence", 0.5),
            "composite": composite_scores.get(ticker, 50),
        }

    ranked_tickers = [r["ticker"] for r in rankings]
    top = ranked_tickers[0] if ranked_tickers else tickers[0]
    bottom = ranked_tickers[-1] if ranked_tickers else tickers[-1]

    # ── Alpha: Cross-Ticker Momentum Comparison ──
    momentum_lines = []
    for t in ranked_tickers:
        d = ticker_data[t]
        momentum_lines.append(
            f"{t}: blended {d['blended']:.1f}%, regime {d['regime']}, "
            f"Hurst {d['hurst']:.3f}, signal {d['signal']}"
        )

    alpha_text = (
        f"CROSS-TICKER MOMENTUM COMPARISON ({n} tickers):\n"
        + "\n".join(momentum_lines) + "\n"
        f"Strongest momentum: {top} (composite {ticker_data[top]['composite']:.1f}, "
        f"blended {ticker_data[top]['blended']:.1f}%). "
        f"Weakest: {bottom} (composite {ticker_data[bottom]['composite']:.1f}). "
        f"Expected return spread: {ticker_data[top]['expected_return']:.1f}% vs "
        f"{ticker_data[bottom]['expected_return']:.1f}%. "
        f"Risk/reward best: {max(tickers, key=lambda t: ticker_data[t]['risk_reward'])} "
        f"({max(ticker_data[t]['risk_reward'] for t in tickers):.2f})."
    )
    alpha_score = 4 if ticker_data[top]["blended"] > 55 else 3

    # ── Beta: Cross-Ticker Risk Comparison ──
    risk_lines = []
    for t in ranked_tickers:
        d = ticker_data[t]
        risk_lines.append(
            f"{t}: VaR99 {d['tail_risk']*100 if isinstance(d['tail_risk'], (int,float)) else 0:.1f}%, "
            f"squeeze {d['squeeze']:.0f}/100, worst loss {d['worst_loss']:.1f}%"
        )

    riskiest = max(tickers, key=lambda t: ticker_data[t]["squeeze"])
    safest = min(tickers, key=lambda t: ticker_data[t]["squeeze"])

    beta_text = (
        f"CROSS-TICKER RISK COMPARISON ({n} tickers):\n"
        + "\n".join(risk_lines) + "\n"
        f"Highest risk: {riskiest} (squeeze {ticker_data[riskiest]['squeeze']:.0f}/100, "
        f"worst loss {ticker_data[riskiest]['worst_loss']:.1f}%). "
        f"Lowest risk: {safest} (squeeze {ticker_data[safest]['squeeze']:.0f}/100). "
        f"Tail risk spread: {min(ticker_data[t]['tail_risk']*100 if isinstance(ticker_data[t]['tail_risk'], (int,float)) else 0 for t in tickers):.1f}% to "
        f"{max(ticker_data[t]['tail_risk']*100 if isinstance(ticker_data[t]['tail_risk'], (int,float)) else 0 for t in tickers):.1f}%. "
    )
    # Check if top-ranked ticker has high risk
    if ticker_data[top]["squeeze"] > 50:
        beta_text += f"WARNING: Top-ranked {top} carries elevated squeeze risk. "
    beta_text += "Portfolio diversification recommended across risk profiles."
    beta_score = 3

    # ── Gamma: Portfolio-Level Senior Review ──
    score_to_verdict = {5: "STRONG BUY", 4: "BUY", 3: "HOLD", 2: "SELL", 1: "STRONG SELL"}

    gamma_text = (
        f"PORTFOLIO REVIEW — {n} tickers analyzed:\n"
    )
    # Per-ticker verdicts
    for t in ranked_tickers:
        d = ticker_data[t]
        alloc = allocation.get(t, 0)
        tone = "FAVORABLE" if d["composite"] > 60 else "NEUTRAL" if d["composite"] > 40 else "CAUTIOUS"
        gamma_text += f"  {t}: {tone} — alloc {alloc:.1f}% (composite {d['composite']:.1f})\n"

    # Risk override check
    risk_override = False
    if ticker_data[top]["squeeze"] > 65 or ticker_data[top]["worst_loss"] < -15:
        risk_override = True
        gamma_text += (
            f"RISK OVERRIDE: {top} ranks #1 by momentum but carries extreme risk "
            f"(squeeze {ticker_data[top]['squeeze']:.0f}, worst loss {ticker_data[top]['worst_loss']:.1f}%). "
            f"Consider reducing allocation or hedging. "
        )

    gamma_text += (
        f"Recommended allocation follows composite scoring with risk adjustment. "
        f"Top pick: {top} | Avoid/reduce: {bottom}."
    )

    gamma_score = alpha_score if not risk_override else max(1, alpha_score - 1)
    gamma_verdict = score_to_verdict.get(gamma_score, "HOLD")

    avg_conf = np.mean([ticker_data[t]["confidence"] for t in tickers]) * 100
    gamma_conf = int(np.clip(avg_conf, 25, 90))

    return {
        "mode": "synthetic",
        "analysts": [
            {
                "name": "Analyst Alpha — Cross-Ticker Momentum",
                "text": alpha_text,
                "verdict": score_to_verdict.get(alpha_score, "HOLD"),
                "confidence": int(np.clip(ticker_data[top]["blended"], 30, 90)),
                "error": None,
            },
            {
                "name": "Analyst Beta — Cross-Ticker Risk",
                "text": beta_text,
                "verdict": score_to_verdict.get(beta_score, "HOLD"),
                "confidence": int(np.clip(70 - ticker_data[riskiest]["squeeze"] * 0.3, 25, 85)),
                "error": None,
            },
            {
                "name": "Analyst Gamma — Portfolio Review",
                "text": gamma_text,
                "verdict": gamma_verdict,
                "confidence": gamma_conf,
                "error": None,
                "review_notes": {
                    "risk_override_applied": risk_override,
                    "top_pick": top,
                    "avoid": bottom,
                },
            },
        ],
        "consensus": {
            "verdict": gamma_verdict,
            "confidence": gamma_conf,
            "reviewed_by": "Analyst Gamma",
        },
    }
