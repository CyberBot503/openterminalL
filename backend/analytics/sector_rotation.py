"""
Sector Rotation & Insider Concentration Analysis.

Computes relative-strength metrics for a sector versus a broad
market proxy, combines with insider-transaction sentiment, and
produces a rotation signal with a Bayesian prior shift.
"""

from __future__ import annotations

import numpy as np


def analyze_sector_rotation(
    returns: np.ndarray,
    sector_returns: np.ndarray | None = None,
    sector_name: str = "Technology",
    insider_data: dict | None = None,
) -> dict:
    """
    Evaluate sector rotation dynamics and insider concentration.

    Args:
        returns: Daily returns for the stock (used as broad-market
                 proxy when sector_returns is provided, or to
                 synthesise both series when it is not).
        sector_returns: Daily returns for the sector ETF.
                        If *None*, a correlated synthetic series is
                        generated from *returns*.
        sector_name: Human-readable sector label.
        insider_data: Dict with ``"buys"`` and ``"sells"`` keys
                      (integer counts or dollar values).  Synthetic
                      data is generated when *None*.

    Returns:
        Dict with RS ratios, momentum, insider sentiment, rotation
        signal, and prior-shift adjustment.
    """
    returns = np.asarray(returns, dtype=float)

    if len(returns) < 20:
        return {"error": "Need >= 20 returns for sector rotation analysis."}

    # ------------------------------------------------------------------
    # Generate synthetic sector returns if not supplied
    # ------------------------------------------------------------------
    if sector_returns is None:
        rng = np.random.default_rng(42)
        noise = rng.normal(0, np.std(returns) * 0.4, size=len(returns))
        sector_returns = returns * 0.8 + noise
    else:
        sector_returns = np.asarray(sector_returns, dtype=float)

    # Align lengths
    n = min(len(returns), len(sector_returns))
    returns = returns[-n:]
    sector_returns = sector_returns[-n:]

    # ------------------------------------------------------------------
    # 1. Relative strength (cumulative return ratio)
    # ------------------------------------------------------------------
    def _cum_ret(arr: np.ndarray, window: int) -> float:
        """Cumulative return over the last *window* observations."""
        w = min(window, len(arr))
        return float(np.exp(np.sum(np.log1p(arr[-w:]))) - 1.0)

    sector_cum_20 = _cum_ret(sector_returns, 20)
    market_cum_20 = _cum_ret(returns, 20)
    sector_cum_60 = _cum_ret(sector_returns, 60)
    market_cum_60 = _cum_ret(returns, 60)

    # Guard against zero denominator
    sector_rs_20d = (1 + sector_cum_20) / (1 + market_cum_20) if abs(1 + market_cum_20) > 1e-9 else 1.0
    sector_rs_60d = (1 + sector_cum_60) / (1 + market_cum_60) if abs(1 + market_cum_60) > 1e-9 else 1.0

    # ------------------------------------------------------------------
    # 2. Sector momentum (annualised sector return)
    # ------------------------------------------------------------------
    sector_momentum_pct = float(np.mean(sector_returns)) * 252 * 100

    # Simulated rank among 11 GICS sectors based on momentum percentile
    momentum_percentile = float(
        np.clip(0.5 + sector_momentum_pct / 100, 0.0, 1.0)
    )
    sector_rank = max(1, min(11, int(round(11 * (1 - momentum_percentile) + 0.5))))

    # ------------------------------------------------------------------
    # 3. Insider concentration
    # ------------------------------------------------------------------
    if insider_data is None:
        rng_ins = np.random.default_rng(7)
        buys = int(rng_ins.integers(5, 50))
        sells = int(rng_ins.integers(5, 50))
    else:
        buys = int(insider_data.get("buys", 0))
        sells = int(insider_data.get("sells", 0))

    total_insider = buys + sells
    if total_insider > 0:
        insider_buy_ratio = buys / total_insider
    else:
        insider_buy_ratio = 0.5  # neutral when no data

    insider_sentiment = insider_buy_ratio * 2.0 - 1.0  # range -1 to +1

    # ------------------------------------------------------------------
    # 4. Rotation signal
    # ------------------------------------------------------------------
    if sector_rs_20d > 1.05 and sector_momentum_pct > 0:
        rotation_signal = "Inflows"
    elif sector_rs_20d < 0.95 and sector_momentum_pct < 0:
        rotation_signal = "Outflows"
    else:
        rotation_signal = "Neutral"

    # ------------------------------------------------------------------
    # 5. Prior probability shift
    #    Insiders net buying AND sector outperforming -> shift up
    # ------------------------------------------------------------------
    prior_shift = 0.0
    if insider_sentiment > 0 and sector_rs_20d > 1.0:
        prior_shift = 0.05
    elif insider_sentiment < 0 and sector_rs_20d < 1.0:
        prior_shift = -0.05
    # Partial credit for mixed signals
    elif insider_sentiment > 0.3:
        prior_shift = 0.02
    elif insider_sentiment < -0.3:
        prior_shift = -0.02

    return {
        "sector_name": sector_name,
        "sector_rs_20d": round(float(sector_rs_20d), 4),
        "sector_rs_60d": round(float(sector_rs_60d), 4),
        "sector_momentum_pct": round(sector_momentum_pct, 2),
        "sector_rank": sector_rank,
        "insider_buy_ratio": round(insider_buy_ratio, 3),
        "insider_sentiment": round(insider_sentiment, 3),
        "rotation_signal": rotation_signal,
        "prior_shift": round(prior_shift, 3),
    }
