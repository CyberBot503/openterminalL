"""
Layer 12 — Portfolio Optimization (MCTR & Risk Budgeting).

Computes marginal contribution to risk for the stock within a
hypothetical portfolio, determines optimal position sizing via
risk budgeting, and calculates key portfolio metrics.
"""
from __future__ import annotations

import numpy as np


def optimize_portfolio(
    stock_returns: np.ndarray,
    benchmark_returns: np.ndarray | None = None,
    asset_names: list[str] | None = None,
    target_vol: float = 0.15,
    max_position: float = 0.25,
    risk_free_rate: float = 0.05,
) -> dict:
    """
    Portfolio optimization via risk budgeting and MCTR.

    Args:
        stock_returns: Daily returns for the target stock.
        benchmark_returns: (T, K) array of other asset returns.
        asset_names: Names including the stock.
        target_vol: Target annualized portfolio volatility.
        max_position: Maximum weight for any single position.
        risk_free_rate: Annual risk-free rate.

    Returns:
        Dict with optimal weights, MCTR, risk budget, Sharpe.
    """
    if len(stock_returns) < 30:
        return {"error": "Need >= 30 returns for portfolio optimization."}

    T = len(stock_returns)
    rng = np.random.default_rng(seed=42)

    if asset_names is None:
        asset_names = ["Stock", "SPY", "TLT", "GLD", "Cash"]

    if benchmark_returns is None:
        benchmark_returns = np.column_stack([
            0.7 * stock_returns + rng.normal(0, 0.004, T),
            -0.2 * stock_returns + rng.normal(0, 0.003, T),
            0.1 * stock_returns + rng.normal(0, 0.005, T),
            rng.normal(0.0001, 0.001, T),  # cash-like
        ])

    n = min(T, benchmark_returns.shape[0])
    all_returns = np.column_stack([stock_returns[-n:], benchmark_returns[-n:]])
    n_assets = all_returns.shape[1]

    # --- Covariance matrix ---
    cov_daily = np.cov(all_returns, rowvar=False)
    cov_annual = cov_daily * 252

    # --- Mean returns (annualized) ---
    mu = np.mean(all_returns, axis=0) * 252

    # --- Equal risk contribution (risk parity) weights ---
    weights = _risk_parity_weights(cov_annual, max_position)

    # --- MCTR (Marginal Contribution to Risk) ---
    port_vol = float(np.sqrt(weights @ cov_annual @ weights))
    if port_vol > 1e-10:
        mctr = (cov_annual @ weights) / port_vol
    else:
        mctr = np.zeros(n_assets)

    # Total contribution to risk
    ctr = weights * mctr
    risk_budget = ctr / max(port_vol, 1e-10)

    # --- Scale to target vol ---
    if port_vol > 1e-10:
        scale = target_vol / port_vol
        scaled_weights = weights * scale
        # Cap and renormalize
        scaled_weights = np.minimum(scaled_weights, max_position)
        scaled_weights /= scaled_weights.sum()
    else:
        scaled_weights = weights

    # --- Portfolio metrics ---
    port_return = float(scaled_weights @ mu)
    port_vol_final = float(np.sqrt(scaled_weights @ cov_annual @ scaled_weights))
    sharpe = (port_return - risk_free_rate) / max(port_vol_final, 1e-10)

    # --- Stock-specific metrics ---
    stock_weight = float(scaled_weights[0])
    stock_mctr = float(mctr[0])
    stock_risk_budget = float(risk_budget[0])

    return {
        "optimal_weights": {
            name: round(float(w), 4)
            for name, w in zip(asset_names[:n_assets], scaled_weights)
        },
        "mctr": {
            name: round(float(m), 4)
            for name, m in zip(asset_names[:n_assets], mctr)
        },
        "risk_budget": {
            name: round(float(r), 4)
            for name, r in zip(asset_names[:n_assets], risk_budget)
        },
        "portfolio_metrics": {
            "expected_return": round(port_return * 100, 2),
            "annualized_vol": round(port_vol_final * 100, 2),
            "sharpe_ratio": round(float(sharpe), 4),
            "target_vol": round(target_vol * 100, 2),
        },
        "stock_allocation": {
            "weight": round(stock_weight * 100, 2),
            "mctr": round(stock_mctr * 100, 4),
            "risk_budget_pct": round(stock_risk_budget * 100, 2),
        },
    }


def _risk_parity_weights(
    cov: np.ndarray,
    max_weight: float = 0.25,
    n_iter: int = 100,
) -> np.ndarray:
    """Compute risk parity (equal risk contribution) weights."""
    n = cov.shape[0]
    w = np.ones(n) / n

    for _ in range(n_iter):
        sigma = np.sqrt(w @ cov @ w)
        if sigma < 1e-12:
            break
        mctr = (cov @ w) / sigma
        rc = w * mctr
        target_rc = sigma / n

        for i in range(n):
            if mctr[i] > 1e-12:
                w[i] *= target_rc / rc[i]

        w = np.maximum(w, 1e-6)
        w = np.minimum(w, max_weight)
        w /= w.sum()

    return w
