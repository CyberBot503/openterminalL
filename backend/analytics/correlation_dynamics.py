"""
Layer 9 — Cross-Asset Correlation Matrix Dynamics.

Computes EWMA rolling correlations between a stock and benchmark
assets, detects correlation regime shifts, and runs a stress test
with elevated correlations to estimate worst-case drawdown.
"""
from __future__ import annotations

import numpy as np


def analyze_correlation_dynamics(
    stock_returns: np.ndarray,
    benchmark_returns: np.ndarray | None = None,
    benchmark_names: list[str] | None = None,
    ewma_lambda: float = 0.94,
    horizon_days: int = 30,
) -> dict:
    """
    EWMA correlation analysis with stress testing.

    Args:
        stock_returns: Daily stock returns.
        benchmark_returns: (T, K) array of benchmark returns.
                          If None, synthetic benchmarks are generated.
        benchmark_names: Names of benchmarks.
        ewma_lambda: EWMA decay factor (0.94 = RiskMetrics standard).
        horizon_days: Stress test horizon.

    Returns:
        Dict with current correlations, stress drawdown, regime info.
    """
    if len(stock_returns) < 30:
        return {"error": "Need >= 30 returns for correlation analysis."}

    T = len(stock_returns)

    if benchmark_names is None:
        benchmark_names = ["SPY", "QQQ", "TLT", "GLD", "VIX"]

    if benchmark_returns is None:
        rng = np.random.default_rng(seed=42)
        K = len(benchmark_names)
        benchmark_returns = np.column_stack([
            0.8 * stock_returns + rng.normal(0, 0.005, T),
            0.9 * stock_returns + rng.normal(0, 0.006, T),
            -0.3 * stock_returns + rng.normal(0, 0.004, T),
            0.1 * stock_returns + rng.normal(0, 0.005, T),
            -0.6 * stock_returns + rng.normal(0, 0.008, T),
        ])

    n = min(T, benchmark_returns.shape[0])
    stock = stock_returns[-n:]
    benchmarks = benchmark_returns[-n:]
    K = benchmarks.shape[1]

    # --- EWMA correlations ---
    current_corrs = {}
    historical_corrs = {}

    for k in range(K):
        name = benchmark_names[k] if k < len(benchmark_names) else f"Bench_{k}"
        ewma_corr = _ewma_correlation(stock, benchmarks[:, k], ewma_lambda)
        current_corrs[name] = round(float(ewma_corr[-1]) if len(ewma_corr) > 0 else 0.0, 4)

        # Historical range
        if len(ewma_corr) > 20:
            historical_corrs[name] = {
                "current": current_corrs[name],
                "mean_60d": round(float(np.mean(ewma_corr[-60:])) if len(ewma_corr) >= 60 else float(np.mean(ewma_corr)), 4),
                "min_60d": round(float(np.min(ewma_corr[-60:])) if len(ewma_corr) >= 60 else float(np.min(ewma_corr)), 4),
                "max_60d": round(float(np.max(ewma_corr[-60:])) if len(ewma_corr) >= 60 else float(np.max(ewma_corr)), 4),
            }

    # --- Correlation regime ---
    avg_abs_corr = float(np.mean([abs(v) for v in current_corrs.values()]))
    if avg_abs_corr > 0.7:
        corr_regime = "High Correlation"
    elif avg_abs_corr > 0.4:
        corr_regime = "Normal"
    else:
        corr_regime = "Decorrelated"

    # --- Stress test: all correlations → 0.85 ---
    stock_vol = float(np.std(stock) * np.sqrt(252))
    bench_vols = [float(np.std(benchmarks[:, k]) * np.sqrt(252)) for k in range(K)]

    # Portfolio: equal weight stock + benchmarks
    n_assets = K + 1
    w = np.ones(n_assets) / n_assets
    vols = np.array([stock_vol] + bench_vols)

    # Normal variance
    normal_corr_matrix = np.eye(n_assets)
    for k in range(K):
        name = benchmark_names[k] if k < len(benchmark_names) else f"Bench_{k}"
        c = current_corrs.get(name, 0.0)
        normal_corr_matrix[0, k + 1] = c
        normal_corr_matrix[k + 1, 0] = c

    normal_cov = np.outer(vols, vols) * normal_corr_matrix
    normal_var = float(w @ normal_cov @ w)

    # Stress variance (all correlations = 0.85)
    stress_corr = np.full((n_assets, n_assets), 0.85)
    np.fill_diagonal(stress_corr, 1.0)
    stress_cov = np.outer(vols, vols) * stress_corr
    stress_var = float(w @ stress_cov @ w)

    # Stress drawdown (99% VaR over horizon)
    horizon_fraction = horizon_days / 252
    stress_drawdown = -2.33 * np.sqrt(stress_var * horizon_fraction)
    normal_drawdown = -2.33 * np.sqrt(normal_var * horizon_fraction)

    # --- Beta drift analysis (Pro-tier) ---
    # Use SPY benchmark (first column) if available, else let analyze_beta_drift
    # generate its own synthetic benchmark.
    spy_returns = benchmarks[:, 0] if K > 0 else None
    beta_drift = analyze_beta_drift(stock, spy_returns)

    return {
        "current_correlations": current_corrs,
        "historical_correlations": historical_corrs,
        "correlation_regime": corr_regime,
        "avg_abs_correlation": round(avg_abs_corr, 4),
        "normal_portfolio_vol": round(np.sqrt(normal_var) * 100, 2),
        "stress_portfolio_vol": round(np.sqrt(stress_var) * 100, 2),
        "normal_drawdown_99": round(normal_drawdown * 100, 2),
        "stress_drawdown_99": round(stress_drawdown * 100, 2),
        "diversification_benefit": round((1 - np.sqrt(normal_var) / np.mean(vols)) * 100, 2),
        "beta_drift": beta_drift,
    }


def analyze_beta_drift(
    stock_returns: np.ndarray,
    benchmark_returns: np.ndarray | None = None,
    window: int = 60,
) -> dict:
    """
    Compute rolling beta drift analysis (Pro-tier feature).

    Calculates rolling OLS beta of a stock against a benchmark,
    detects drift from the long-term mean, and scores stability.

    Args:
        stock_returns: Daily stock returns array.
        benchmark_returns: Daily benchmark returns (defaults to synthetic SPY).
        window: Rolling window size for beta calculation.

    Returns:
        Dict with current_beta, mean_beta, std_beta, rolling_betas,
        drift_detected, drift_direction, beta_stability_score,
        and beta_percentile.
    """
    T = len(stock_returns)
    if T < window:
        return {
            "current_beta": None,
            "error": f"Need >= {window} returns for beta drift analysis.",
        }

    # Default benchmark: synthetic SPY (high correlation with stock)
    if benchmark_returns is None:
        rng = np.random.default_rng(seed=42)
        benchmark_returns = 0.8 * stock_returns + rng.normal(0, 0.005, T)

    n = min(T, len(benchmark_returns))
    stock = stock_returns[-n:]
    bench = benchmark_returns[-n:]

    # --- Rolling OLS beta (slope of stock ~ benchmark) ---
    rolling_betas: list[float] = []
    for i in range(window, n + 1):
        y = stock[i - window : i]
        x = bench[i - window : i]
        x_mean = np.mean(x)
        y_mean = np.mean(y)
        cov_xy = np.sum((x - x_mean) * (y - y_mean))
        var_x = np.sum((x - x_mean) ** 2)
        beta = cov_xy / var_x if var_x > 1e-12 else 0.0
        rolling_betas.append(float(beta))

    if len(rolling_betas) == 0:
        return {
            "current_beta": None,
            "error": "Not enough data to compute rolling betas.",
        }

    betas_arr = np.array(rolling_betas)
    current_beta = rolling_betas[-1]
    mean_beta = float(np.mean(betas_arr))
    std_beta = float(np.std(betas_arr))

    # --- Drift detection: current beta > 1 std from long-term mean ---
    if std_beta > 1e-8:
        z_score = (current_beta - mean_beta) / std_beta
        drift_detected = abs(z_score) > 1.0
    else:
        z_score = 0.0
        drift_detected = False

    if z_score > 1.0:
        drift_direction = "expanding"
    elif z_score < -1.0:
        drift_direction = "contracting"
    else:
        drift_direction = "stable"

    # --- Beta stability score (inverse of coefficient of variation, 0-100) ---
    if abs(mean_beta) > 1e-8:
        cv = std_beta / abs(mean_beta)
        # Lower CV = more stable. Map CV 0->100, CV>=1->0
        beta_stability_score = max(0.0, min(100.0, (1.0 - cv) * 100.0))
    else:
        beta_stability_score = 0.0

    # --- Beta percentile (where current sits in historical distribution) ---
    beta_percentile = float(np.mean(betas_arr <= current_beta) * 100.0)

    # Return last 60 values (or all if fewer)
    tail_betas = rolling_betas[-60:]

    return {
        "current_beta": round(current_beta, 4),
        "mean_beta": round(mean_beta, 4),
        "std_beta": round(std_beta, 4),
        "rolling_betas": [round(b, 4) for b in tail_betas],
        "drift_detected": bool(drift_detected),
        "drift_direction": drift_direction,
        "beta_stability_score": round(beta_stability_score, 2),
        "beta_percentile": round(beta_percentile, 2),
    }


def _ewma_correlation(x: np.ndarray, y: np.ndarray, lam: float) -> np.ndarray:
    """Compute EWMA rolling correlation."""
    n = len(x)
    if n < 5:
        return np.array([float(np.corrcoef(x, y)[0, 1])])

    mx = np.mean(x[:5])
    my = np.mean(y[:5])
    var_x = np.var(x[:5])
    var_y = np.var(y[:5])
    cov_xy = float(np.cov(x[:5], y[:5])[0, 1])

    corrs = []
    for i in range(5, n):
        mx = lam * mx + (1 - lam) * x[i]
        my = lam * my + (1 - lam) * y[i]
        var_x = lam * var_x + (1 - lam) * (x[i] - mx) ** 2
        var_y = lam * var_y + (1 - lam) * (y[i] - my) ** 2
        cov_xy = lam * cov_xy + (1 - lam) * (x[i] - mx) * (y[i] - my)

        denom = np.sqrt(max(var_x, 1e-12) * max(var_y, 1e-12))
        corrs.append(cov_xy / denom)

    return np.array(corrs)
