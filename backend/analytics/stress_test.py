"""
Layer 14 — Systemic Stress Test.

Applies historical crisis scenarios and hypothetical shocks
to the stock position, computing drawdowns and recovery times.
"""
from __future__ import annotations

import numpy as np


def run_stress_test(
    current_price: float,
    annual_vol: float = 0.30,
    beta: float = 1.0,
    sector: str = "Technology",
    position_size: float = 100_000,
    leverage: float = 1.0,
) -> dict:
    """
    Run systemic stress tests across historical and hypothetical scenarios.

    Args:
        current_price: Current stock price.
        annual_vol: Annualized volatility.
        beta: Stock beta to market.
        sector: Stock sector for sector-specific shocks.
        position_size: Notional position size in USD.
        leverage: Portfolio leverage.

    Returns:
        Dict with stress scenario results, worst-case loss, recovery estimates.
    """
    scenarios = _get_stress_scenarios(sector)
    results = {}

    for name, scenario in scenarios.items():
        market_shock = scenario["market_shock"]
        vol_multiplier = scenario["vol_multiplier"]
        duration_days = scenario["duration_days"]
        sector_extra = scenario.get("sector_extra", 0.0)

        # Stock-specific shock = beta * market + sector overlay
        stock_shock = beta * market_shock + sector_extra
        stock_shock *= leverage

        # Vol-adjusted shock (higher vol stocks have wider dispersion)
        vol_factor = annual_vol / 0.20  # normalized to 20% baseline
        adjusted_shock = stock_shock * min(vol_factor, 2.0)

        # Dollar loss
        dollar_loss = position_size * adjusted_shock
        pct_loss = adjusted_shock * 100

        # Recovery estimate (days to recover assuming drift = r)
        if adjusted_shock < 0:
            daily_drift = 0.08 / 252  # assume 8% annual recovery drift
            recovery_days = int(abs(adjusted_shock) / daily_drift) if daily_drift > 0 else 999
        else:
            recovery_days = 0

        results[name] = {
            "market_shock_pct": round(market_shock * 100, 1),
            "stock_shock_pct": round(pct_loss, 1),
            "dollar_loss": round(dollar_loss, 0),
            "recovery_days_est": min(recovery_days, 500),
            "duration_days": duration_days,
            "severity": _severity_label(adjusted_shock),
        }

    # --- Summary metrics ---
    worst_scenario = min(results.items(), key=lambda x: x[1]["stock_shock_pct"])
    avg_shock = float(np.mean([r["stock_shock_pct"] for r in results.values()]))

    # Survival check: can the position survive worst case?
    worst_loss_pct = abs(worst_scenario[1]["stock_shock_pct"])
    if leverage > 1:
        margin_call_threshold = (1 / leverage - 1) * 100  # e.g. 2x leverage → -50%
        survives_worst = worst_loss_pct < abs(margin_call_threshold)
    else:
        survives_worst = True

    return {
        "scenarios": results,
        "summary": {
            "worst_case_scenario": worst_scenario[0],
            "worst_case_loss_pct": worst_scenario[1]["stock_shock_pct"],
            "worst_case_dollar_loss": worst_scenario[1]["dollar_loss"],
            "avg_stress_loss_pct": round(avg_shock, 1),
            "survives_worst_case": survives_worst,
            "position_size": position_size,
            "leverage": leverage,
        },
    }


def _get_stress_scenarios(sector: str) -> dict:
    """Historical and hypothetical stress scenarios."""
    sector_shocks = {
        "Technology": -0.05,
        "Healthcare": -0.03,
        "Financials": -0.08,
        "Energy": -0.06,
        "Consumer": -0.04,
        "Real Estate": -0.07,
        "Utilities": -0.02,
        "Materials": -0.05,
        "Industrials": -0.04,
    }
    sector_extra = sector_shocks.get(sector, -0.04)

    return {
        "2008 GFC": {
            "market_shock": -0.55,
            "vol_multiplier": 3.5,
            "duration_days": 350,
            "sector_extra": sector_extra * 2,
        },
        "2020 COVID Crash": {
            "market_shock": -0.34,
            "vol_multiplier": 4.0,
            "duration_days": 23,
            "sector_extra": sector_extra,
        },
        "2022 Rate Shock": {
            "market_shock": -0.25,
            "vol_multiplier": 1.8,
            "duration_days": 280,
            "sector_extra": sector_extra * 1.5,
        },
        "Flash Crash (-10% day)": {
            "market_shock": -0.10,
            "vol_multiplier": 5.0,
            "duration_days": 1,
            "sector_extra": sector_extra * 0.5,
        },
        "Rates +200bp Shock": {
            "market_shock": -0.15,
            "vol_multiplier": 2.0,
            "duration_days": 60,
            "sector_extra": -0.08 if sector == "Technology" else -0.03,
        },
        "Liquidity Crisis": {
            "market_shock": -0.20,
            "vol_multiplier": 3.0,
            "duration_days": 45,
            "sector_extra": sector_extra * 1.2,
        },
    }


def _severity_label(shock: float) -> str:
    pct = abs(shock) * 100
    if pct > 40:
        return "Catastrophic"
    elif pct > 25:
        return "Severe"
    elif pct > 15:
        return "Significant"
    elif pct > 5:
        return "Moderate"
    else:
        return "Mild"
