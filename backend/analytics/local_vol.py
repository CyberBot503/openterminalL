"""
Layer 5 — Local Volatility Surface (Dupire).

Builds an implied volatility surface from options data (or synthetic),
applies Dupire's formula via finite differences to compute local
volatilities, and computes surface divergence score.
"""
from __future__ import annotations

import numpy as np


def calibrate_local_vol(
    spot: float,
    risk_free_rate: float = 0.05,
    options_data: list[dict] | None = None,
    returns: np.ndarray | None = None,
) -> dict:
    """
    Build local volatility surface.

    Args:
        spot: Current stock price.
        risk_free_rate: Annual risk-free rate.
        options_data: List of dicts with keys: strike, expiry, iv.
                      If None, a synthetic surface is generated.
        returns: Historical returns (used for synthetic surface generation).

    Returns:
        Dict with local_vol_grid, surface_divergence_score, skew metrics.
    """
    if spot <= 0:
        return {"error": "Spot price must be positive."}

    r = risk_free_rate

    if options_data and len(options_data) >= 5:
        strikes, expiries, ivs = _parse_options(options_data)
    else:
        strikes, expiries, ivs = _synthetic_surface(spot, returns)

    moneyness = strikes / spot

    n_strikes = 15
    n_expiries = 8
    K_grid = np.linspace(moneyness.min(), moneyness.max(), n_strikes)
    T_grid = np.linspace(max(expiries.min(), 1 / 252), expiries.max(), n_expiries)

    iv_surface = _interpolate_surface(moneyness, expiries, ivs, K_grid, T_grid)
    local_vol_grid = _dupire_local_vol(iv_surface, K_grid, T_grid, spot, r)

    atm_idx = np.argmin(np.abs(K_grid - 1.0))
    atm_vol = float(np.mean(iv_surface[atm_idx, :]))
    if atm_vol > 0:
        divergence = float(np.sqrt(np.mean((local_vol_grid - atm_vol) ** 2)) / atm_vol)
    else:
        divergence = 0.0

    skew_25d = []
    for t_idx in range(n_expiries):
        col = iv_surface[:, t_idx]
        put_25d_idx = max(0, int(n_strikes * 0.25))
        call_25d_idx = min(n_strikes - 1, int(n_strikes * 0.75))
        skew = float(col[put_25d_idx] - col[call_25d_idx])
        skew_25d.append(round(skew, 4))

    term_structure = []
    for t_idx in range(n_expiries):
        term_structure.append({
            "expiry": round(float(T_grid[t_idx]), 4),
            "atm_iv": round(float(iv_surface[atm_idx, t_idx]), 4),
            "atm_local_vol": round(float(local_vol_grid[atm_idx, t_idx]), 4),
        })

    return {
        "surface_divergence_score": round(divergence, 4),
        "skew_25d": skew_25d,
        "term_structure": term_structure,
        "grid_shape": [n_strikes, n_expiries],
        "moneyness_range": [round(float(K_grid[0]), 4), round(float(K_grid[-1]), 4)],
        "expiry_range": [round(float(T_grid[0]), 4), round(float(T_grid[-1]), 4)],
        "atm_implied_vol": round(atm_vol, 4),
        "mean_local_vol": round(float(np.mean(local_vol_grid)), 4),
    }


def _parse_options(data: list[dict]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    strikes = np.array([d["strike"] for d in data], dtype=float)
    expiries = np.array([d["expiry"] for d in data], dtype=float)
    ivs = np.array([d["iv"] for d in data], dtype=float)
    return strikes, expiries, ivs


def _synthetic_surface(
    spot: float,
    returns: np.ndarray | None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Generate a realistic synthetic IV surface."""
    base_vol = float(np.std(returns) * np.sqrt(252)) if returns is not None and len(returns) > 10 else 0.30

    strikes_list = []
    expiries_list = []
    ivs_list = []

    for T in [0.08, 0.17, 0.25, 0.5, 0.75, 1.0]:
        for m in np.linspace(0.80, 1.20, 12):
            K = spot * m
            skew = 0.15 * (1.0 - m) if m < 1.0 else 0.05 * (m - 1.0)
            term = 0.02 * np.sqrt(T)
            iv = base_vol + skew + term
            iv = max(iv, 0.05)
            strikes_list.append(K)
            expiries_list.append(T)
            ivs_list.append(iv)

    return np.array(strikes_list), np.array(expiries_list), np.array(ivs_list)


def _interpolate_surface(
    moneyness: np.ndarray,
    expiries: np.ndarray,
    ivs: np.ndarray,
    K_grid: np.ndarray,
    T_grid: np.ndarray,
) -> np.ndarray:
    """Interpolate scattered IV data onto regular grid using inverse-distance."""
    n_k = len(K_grid)
    n_t = len(T_grid)
    surface = np.zeros((n_k, n_t))

    for i, k in enumerate(K_grid):
        for j, t in enumerate(T_grid):
            dk = (moneyness - k) ** 2
            dt_val = (expiries - t) ** 2
            dist = np.sqrt(dk + dt_val)
            dist = np.maximum(dist, 1e-10)
            weights = 1.0 / dist ** 2
            surface[i, j] = float(np.sum(weights * ivs) / np.sum(weights))

    return surface


def _dupire_local_vol(
    iv_surface: np.ndarray,
    K_grid: np.ndarray,
    T_grid: np.ndarray,
    spot: float,
    r: float,
) -> np.ndarray:
    """Compute local vol via Dupire's formula with finite differences."""
    n_k, n_t = iv_surface.shape
    local_vol = np.zeros_like(iv_surface)

    for i in range(n_k):
        for j in range(n_t):
            sigma = iv_surface[i, j]
            K = K_grid[i] * spot
            T = T_grid[j]

            if T < 1e-6 or sigma < 1e-6:
                local_vol[i, j] = sigma
                continue

            if j < n_t - 1:
                dsigma_dT = (iv_surface[i, j + 1] - sigma) / (T_grid[j + 1] - T)
            else:
                dsigma_dT = 0.0

            if 0 < i < n_k - 1:
                dsigma_dK = (iv_surface[i + 1, j] - iv_surface[i - 1, j]) / (
                    (K_grid[i + 1] - K_grid[i - 1]) * spot
                )
            else:
                dsigma_dK = 0.0

            if 0 < i < n_k - 1:
                d2sigma_dK2 = (
                    iv_surface[i + 1, j] - 2 * sigma + iv_surface[i - 1, j]
                ) / (((K_grid[i + 1] - K_grid[i - 1]) * spot / 2) ** 2)
            else:
                d2sigma_dK2 = 0.0

            d1 = (np.log(spot / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * np.sqrt(T))

            numerator = sigma ** 2 + 2 * sigma * T * (dsigma_dT + r * K * dsigma_dK)
            denominator = (1 + K * d1 * np.sqrt(T) * dsigma_dK) ** 2 + (
                K ** 2 * T * sigma * (d2sigma_dK2 - d1 * np.sqrt(T) * dsigma_dK ** 2)
            )

            if denominator > 1e-10 and numerator > 0:
                local_vol[i, j] = float(np.sqrt(numerator / denominator))
            else:
                local_vol[i, j] = sigma

    return local_vol
