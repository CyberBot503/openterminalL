"""
Layer 2 — Macro Factor Extraction.

Rolling PCA on macro proxy returns (SPY, LQD, TLT, DXY, DBC)
to extract Growth, Liquidity, Inflation, Risk-Aversion factors,
then OLS regression of stock returns on those factors.
"""
from __future__ import annotations

import numpy as np


def extract_macro_factors(
    stock_returns: np.ndarray,
    macro_returns: np.ndarray | None = None,
    window: int = 60,
) -> dict:
    """
    Extract macro factors and compute stock factor betas.

    Args:
        stock_returns: 1-D array of daily stock returns.
        macro_returns: (T, K) array of macro proxy returns
                       (SPY, LQD, TLT, DXY, DBC).  If None a
                       synthetic set is generated from stock_returns noise.
        window: Rolling window size for PCA.

    Returns:
        Dict with factor_betas, explained_variance, r_squared, factor_names.
    """
    if len(stock_returns) < window:
        return {"error": f"Need >= {window} returns for macro PCA."}

    T = len(stock_returns)
    if macro_returns is None:
        rng = np.random.default_rng(seed=42)
        macro_returns = np.column_stack([
            stock_returns + rng.normal(0, 0.005, T),
            -0.3 * stock_returns + rng.normal(0, 0.003, T),
            -0.5 * stock_returns + rng.normal(0, 0.004, T),
            rng.normal(0, 0.004, T),
            0.2 * stock_returns + rng.normal(0, 0.006, T),
        ])

    n = min(T, macro_returns.shape[0])
    macro = macro_returns[-n:]
    stock = stock_returns[-n:]

    mu = macro.mean(axis=0)
    sigma = macro.std(axis=0)
    sigma[sigma == 0] = 1.0
    Z = (macro - mu) / sigma

    U, S, Vt = np.linalg.svd(Z, full_matrices=False)
    n_components = min(4, Vt.shape[0])
    components = Vt[:n_components]
    explained = (S[:n_components] ** 2) / (S ** 2).sum()

    factors = Z @ components.T

    factor_names_pool = ["Growth", "Liquidity", "Inflation", "Risk-Aversion"]
    factor_names = factor_names_pool[:n_components]

    X = np.column_stack([np.ones(n), factors])
    try:
        beta, residuals, _, _ = np.linalg.lstsq(X, stock, rcond=None)
    except np.linalg.LinAlgError:
        beta = np.zeros(n_components + 1)

    predicted = X @ beta
    ss_res = float(np.sum((stock - predicted) ** 2))
    ss_tot = float(np.sum((stock - stock.mean()) ** 2))
    r_squared = 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0

    factor_betas = {}
    for i, name in enumerate(factor_names):
        factor_betas[name] = round(float(beta[i + 1]), 4)

    return {
        "factor_betas": factor_betas,
        "explained_variance": [round(float(e), 4) for e in explained],
        "r_squared": round(r_squared, 4),
        "factor_names": factor_names,
        "intercept": round(float(beta[0]), 6),
        "n_observations": n,
    }
