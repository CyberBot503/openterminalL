"""
Layer 4 — Heston Stochastic Volatility Model.

Calibrates Heston parameters via method-of-moments, then runs
Euler-Maruyama Monte Carlo with Cholesky-decomposed correlated
Brownian motions to produce a forward price distribution.
"""
from __future__ import annotations

import numpy as np


def run_heston_model(
    returns: np.ndarray,
    current_price: float,
    horizon_days: int = 30,
    num_paths: int = 10_000,
    dt: float = 1.0 / 252,
    risk_free_rate: float = 0.05,
) -> dict:
    """
    Calibrate Heston model and run Monte Carlo simulation.

    Args:
        returns: Historical daily returns.
        current_price: Current stock price.
        horizon_days: Simulation horizon in trading days.
        num_paths: Number of MC paths.
        dt: Time step (default 1 trading day).
        risk_free_rate: Annual risk-free rate.

    Returns:
        Dict with calibrated params, price distribution, percentiles.
    """
    if len(returns) < 60:
        return {"error": "Need >= 60 returns for Heston calibration."}

    params = _calibrate_heston_mom(returns)

    kappa = params["kappa"]
    theta = params["theta"]
    xi = params["xi"]
    rho = params["rho"]
    v0 = params["v0"]

    rng = np.random.default_rng(seed=42)
    L = np.array([[1.0, 0.0], [rho, np.sqrt(1.0 - rho ** 2)]])

    prices = np.full(num_paths, current_price)
    variances = np.full(num_paths, v0)

    for _ in range(horizon_days):
        Z = rng.standard_normal((num_paths, 2))
        W = Z @ L.T
        sqrt_v = np.sqrt(np.maximum(variances, 0.0))

        prices *= np.exp(
            (risk_free_rate - 0.5 * variances) * dt
            + sqrt_v * np.sqrt(dt) * W[:, 0]
        )
        variances += kappa * (theta - variances) * dt + xi * sqrt_v * np.sqrt(dt) * W[:, 1]
        variances = np.maximum(variances, 1e-8)

    terminal_returns = (prices - current_price) / current_price

    pct_5 = float(np.percentile(prices, 5))
    pct_25 = float(np.percentile(prices, 25))
    pct_50 = float(np.percentile(prices, 50))
    pct_75 = float(np.percentile(prices, 75))
    pct_95 = float(np.percentile(prices, 95))

    return {
        "params": {
            "kappa": round(kappa, 4),
            "theta": round(theta, 6),
            "xi": round(xi, 4),
            "rho": round(rho, 4),
            "v0": round(v0, 6),
        },
        "simulation": {
            "horizon_days": horizon_days,
            "num_paths": num_paths,
            "median_price": round(pct_50, 2),
            "5th_percentile": round(pct_5, 2),
            "25th_percentile": round(pct_25, 2),
            "75th_percentile": round(pct_75, 2),
            "95th_percentile": round(pct_95, 2),
            "mean_price": round(float(np.mean(prices)), 2),
            "std_price": round(float(np.std(prices)), 2),
        },
        "return_distribution": {
            "mean": round(float(np.mean(terminal_returns)) * 100, 2),
            "std": round(float(np.std(terminal_returns)) * 100, 2),
            "skew": round(float(_skew(terminal_returns)), 4),
            "kurtosis": round(float(_kurt(terminal_returns)), 4),
        },
    }


def _calibrate_heston_mom(returns: np.ndarray) -> dict:
    """Method-of-moments calibration for Heston parameters."""
    rv = returns ** 2
    v0 = float(np.mean(rv[-20:]))
    theta = float(np.mean(rv))

    rv_centered = rv - theta
    if len(rv_centered) > 1:
        autocov = float(np.mean(rv_centered[:-1] * rv_centered[1:]))
        autovar = float(np.var(rv_centered))
        if autovar > 1e-12:
            ac1 = autocov / autovar
            ac1_clipped = np.clip(ac1, 0.01, 0.99)
            kappa = float(-np.log(ac1_clipped) * 252)
        else:
            kappa = 2.0
    else:
        kappa = 2.0

    kappa = float(np.clip(kappa, 0.5, 20.0))

    kurt = float(_kurt(returns))
    xi_sq = max(kurt * 2 * kappa * theta / 3, 1e-6)
    xi = float(np.sqrt(xi_sq))
    xi = float(np.clip(xi, 0.05, 3.0))

    if len(returns) > 1:
        delta_rv = np.diff(rv)
        ret_trim = returns[1:]
        n = min(len(delta_rv), len(ret_trim))
        if n > 5:
            corr_matrix = np.corrcoef(ret_trim[-n:], delta_rv[-n:])
            rho = float(corr_matrix[0, 1])
            if np.isnan(rho):
                rho = -0.7
        else:
            rho = -0.7
    else:
        rho = -0.7

    rho = float(np.clip(rho, -0.95, 0.0))

    feller = 2 * kappa * theta
    if feller <= xi ** 2:
        xi = float(np.sqrt(0.9 * feller))

    return {"kappa": kappa, "theta": theta, "xi": xi, "rho": rho, "v0": v0}


def _skew(x: np.ndarray) -> float:
    n = len(x)
    if n < 3:
        return 0.0
    m = np.mean(x)
    s = np.std(x)
    if s < 1e-12:
        return 0.0
    return float((n / ((n - 1) * (n - 2))) * np.sum(((x - m) / s) ** 3))


def _kurt(x: np.ndarray) -> float:
    n = len(x)
    if n < 4:
        return 0.0
    m = np.mean(x)
    s = np.std(x)
    if s < 1e-12:
        return 0.0
    k = float(np.mean(((x - m) / s) ** 4))
    return k - 3.0
