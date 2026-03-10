"""
Layer 8 — Bayesian Catalyst Event Tree.

Models upcoming catalysts (earnings, FDA decisions, M&A, etc.)
as a probability tree. Each branch draws an outcome, applies a
price jump, then runs GBM for the remaining horizon.
"""
from __future__ import annotations

import numpy as np


def build_catalyst_tree(
    current_price: float,
    annual_vol: float = 0.30,
    risk_free_rate: float = 0.05,
    horizon_days: int = 60,
    catalysts: list[dict] | None = None,
    n_simulations: int = 5000,
) -> dict:
    """
    Build a probability-weighted catalyst event tree.

    Args:
        current_price: Current stock price.
        annual_vol: Annualized volatility.
        risk_free_rate: Annual risk-free rate.
        horizon_days: Forward-looking horizon in trading days.
        catalysts: List of catalyst dicts, each with:
            - name: str
            - day: int (trading day when catalyst occurs)
            - outcomes: list of {label, probability, price_impact}
        n_simulations: Number of MC paths per branch.

    Returns:
        Dict with expected value, upside probability, scenario distribution.
    """
    if catalysts is None:
        catalysts = _default_catalysts()

    # Validate catalyst probabilities
    for cat in catalysts:
        total_prob = sum(o["probability"] for o in cat["outcomes"])
        if abs(total_prob - 1.0) > 0.01:
            # Normalize
            for o in cat["outcomes"]:
                o["probability"] /= total_prob

    rng = np.random.default_rng(seed=42)
    dt = 1.0 / 252
    drift = (risk_free_rate - 0.5 * annual_vol ** 2) * dt
    diffusion = annual_vol * np.sqrt(dt)

    # Sort catalysts by day
    catalysts = sorted(catalysts, key=lambda c: c["day"])

    all_terminal_prices = []
    scenario_results = {}

    for cat in catalysts:
        for outcome in cat["outcomes"]:
            label = f"{cat['name']}: {outcome['label']}"
            prob = outcome["probability"]
            impact = outcome["price_impact"]

            # Run GBM paths with this catalyst outcome
            prices = np.full(n_simulations, current_price)

            # GBM before catalyst
            for d in range(min(cat["day"], horizon_days)):
                Z = rng.standard_normal(n_simulations)
                prices *= np.exp(drift + diffusion * Z)

            # Apply catalyst impact
            prices *= (1.0 + impact)

            # GBM after catalyst
            remaining = horizon_days - cat["day"]
            if remaining > 0:
                for d in range(remaining):
                    Z = rng.standard_normal(n_simulations)
                    prices *= np.exp(drift + diffusion * Z)

            weighted_prices = prices  # weight applied in aggregation
            all_terminal_prices.append((prob, prices))

            scenario_results[label] = {
                "probability": round(prob, 4),
                "price_impact": round(impact * 100, 2),
                "expected_price": round(float(np.mean(prices)), 2),
                "median_price": round(float(np.median(prices)), 2),
                "upside_pct": round(float(np.mean(prices > current_price)) * 100, 1),
            }

    # Probability-weighted terminal distribution
    if all_terminal_prices:
        total_weight = sum(p for p, _ in all_terminal_prices)
        expected_price = sum(
            p * float(np.mean(prices)) for p, prices in all_terminal_prices
        ) / total_weight

        # Weighted upside probability
        upside_prob = sum(
            p * float(np.mean(prices > current_price)) for p, prices in all_terminal_prices
        ) / total_weight

        # Build combined distribution for percentiles
        combined = np.concatenate([prices for _, prices in all_terminal_prices])
    else:
        expected_price = current_price
        upside_prob = 0.5
        combined = np.array([current_price])

    return {
        "expected_value": round(expected_price, 2),
        "expected_return_pct": round((expected_price / current_price - 1) * 100, 2),
        "upside_probability": round(upside_prob, 4),
        "scenario_distribution": scenario_results,
        "percentiles": {
            "5th": round(float(np.percentile(combined, 5)), 2),
            "25th": round(float(np.percentile(combined, 25)), 2),
            "50th": round(float(np.percentile(combined, 50)), 2),
            "75th": round(float(np.percentile(combined, 75)), 2),
            "95th": round(float(np.percentile(combined, 95)), 2),
        },
        "n_catalysts": len(catalysts),
        "catalyst_names": [c["name"] for c in catalysts],
    }


def _default_catalysts() -> list[dict]:
    """Default catalyst set for demo/fallback."""
    return [
        {
            "name": "Earnings Report",
            "day": 15,
            "outcomes": [
                {"label": "Beat & Raise", "probability": 0.30, "price_impact": 0.08},
                {"label": "In-Line", "probability": 0.40, "price_impact": -0.01},
                {"label": "Miss", "probability": 0.20, "price_impact": -0.10},
                {"label": "Major Miss", "probability": 0.10, "price_impact": -0.18},
            ],
        },
        {
            "name": "Product Launch",
            "day": 30,
            "outcomes": [
                {"label": "Strong Reception", "probability": 0.35, "price_impact": 0.05},
                {"label": "Neutral", "probability": 0.45, "price_impact": 0.0},
                {"label": "Disappointing", "probability": 0.20, "price_impact": -0.04},
            ],
        },
        {
            "name": "Regulatory Decision",
            "day": 45,
            "outcomes": [
                {"label": "Approved", "probability": 0.60, "price_impact": 0.03},
                {"label": "Delayed", "probability": 0.25, "price_impact": -0.02},
                {"label": "Rejected", "probability": 0.15, "price_impact": -0.12},
            ],
        },
    ]
