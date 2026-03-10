"""
Monte Carlo Value-at-Risk simulation.

Generates thousands of portfolio return scenarios using historical
covariance structure to estimate tail risk.
"""

from __future__ import annotations

import numpy as np


def run_monte_carlo_var(
    returns: np.ndarray,
    num_simulations: int = 10_000,
    horizon_days: int = 10,
    confidence_levels: list[float] | None = None,
) -> dict:
    """
    Run Monte Carlo VaR simulation.

    Args:
        returns: Array of historical portfolio returns.
        num_simulations: Number of simulation paths.
        horizon_days: Risk horizon in trading days.
        confidence_levels: VaR confidence levels (default: 95%, 99%).

    Returns:
        Dict with VaR estimates, expected shortfall, and simulation stats.
    """
    if confidence_levels is None:
        confidence_levels = [0.95, 0.99]

    if len(returns) < 30:
        return {"error": "Insufficient data for Monte Carlo simulation (need 30+ returns)."}

    mu = np.mean(returns)
    sigma = np.std(returns)

    # Simulate paths: geometric Brownian motion
    dt = 1.0 / 252
    simulated_returns = np.zeros(num_simulations)

    rng = np.random.default_rng(seed=42)

    for i in range(num_simulations):
        daily_shocks = rng.normal(mu * dt, sigma * np.sqrt(dt), size=horizon_days)
        cumulative = np.sum(daily_shocks)
        simulated_returns[i] = cumulative

    # Calculate VaR at each confidence level
    var_results = {}
    for cl in confidence_levels:
        percentile = (1 - cl) * 100
        var_value = float(np.percentile(simulated_returns, percentile))
        # Expected Shortfall (CVaR) — average of losses beyond VaR
        tail = simulated_returns[simulated_returns <= var_value]
        es = float(np.mean(tail)) if len(tail) > 0 else var_value

        var_results[f"{int(cl * 100)}%"] = {
            "var": round(var_value * 100, 4),
            "expected_shortfall": round(es * 100, 4),
        }

    # Distribution stats
    return {
        "var": var_results,
        "simulation_stats": {
            "num_simulations": num_simulations,
            "horizon_days": horizon_days,
            "mean_return": round(float(np.mean(simulated_returns)) * 100, 4),
            "std_return": round(float(np.std(simulated_returns)) * 100, 4),
            "min_return": round(float(np.min(simulated_returns)) * 100, 4),
            "max_return": round(float(np.max(simulated_returns)) * 100, 4),
            "skewness": round(float(_skewness(simulated_returns)), 4),
            "kurtosis": round(float(_kurtosis(simulated_returns)), 4),
        },
        "histogram": _build_histogram(simulated_returns, bins=50),
    }


def _skewness(x: np.ndarray) -> float:
    n = len(x)
    mean = np.mean(x)
    std = np.std(x)
    if std == 0:
        return 0.0
    return float((n / ((n - 1) * (n - 2))) * np.sum(((x - mean) / std) ** 3)) if n > 2 else 0.0


def _kurtosis(x: np.ndarray) -> float:
    n = len(x)
    mean = np.mean(x)
    std = np.std(x)
    if std == 0 or n < 4:
        return 0.0
    k = (n * (n + 1)) / ((n - 1) * (n - 2) * (n - 3)) * np.sum(((x - mean) / std) ** 4)
    return float(k - (3 * (n - 1) ** 2) / ((n - 2) * (n - 3)))


def _build_histogram(data: np.ndarray, bins: int = 50) -> dict:
    counts, bin_edges = np.histogram(data, bins=bins)
    return {
        "counts": counts.tolist(),
        "bin_edges": [round(float(e) * 100, 4) for e in bin_edges],
    }
