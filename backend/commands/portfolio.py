"""
Portfolio & Risk Management: PORT command.

Monte Carlo VaR simulation, GARCH stress testing,
performance attribution, and risk metrics.
"""

from __future__ import annotations

import numpy as np
from openbb import obb

from commands.registry import register, ParsedCommand
from analytics.monte_carlo import run_monte_carlo_var
from analytics.garch import fit_garch_model


def _to_records(result) -> list[dict]:
    try:
        df = result.to_df().reset_index()
        for col in df.select_dtypes(include=["datetime64", "datetimetz"]).columns:
            df[col] = df[col].astype(str)
        return df.to_dict(orient="records")
    except Exception:
        return []


@register("PORT", view="PortfolioView")
async def port_handler(cmd: ParsedCommand) -> dict:
    """
    Portfolio analysis with risk metrics.

    If a ticker is provided, analyze it as a single-stock portfolio.
    Otherwise, use a demo portfolio.
    """
    # Demo portfolio if no specific ticker
    holdings = {}
    if cmd.ticker:
        holdings = {cmd.ticker: 1.0}
    else:
        holdings = {
            "AAPL": 0.20, "MSFT": 0.20, "GOOGL": 0.15,
            "AMZN": 0.15, "JPM": 0.10, "JNJ": 0.10,
            "XOM": 0.05, "GLD": 0.05,
        }

    # Fetch historical prices for all holdings
    returns_data = {}
    for ticker, weight in holdings.items():
        try:
            prices = obb.equity.price.historical(ticker, period="2y")
            df = prices.to_df()
            if "close" in df.columns:
                returns_data[ticker] = df["close"].pct_change().dropna().values
        except Exception:
            continue

    if not returns_data:
        return {"error": "Could not fetch price data for portfolio holdings."}

    # Align return series to same length
    min_len = min(len(r) for r in returns_data.values())
    aligned = {t: r[-min_len:] for t, r in returns_data.items()}
    weights = np.array([holdings[t] for t in aligned])
    returns_matrix = np.column_stack([aligned[t] for t in aligned])

    # Portfolio returns
    port_returns = returns_matrix @ weights
    cumulative = (1 + port_returns).cumprod()

    # Basic risk metrics
    annual_return = float(np.mean(port_returns) * 252)
    annual_vol = float(np.std(port_returns) * np.sqrt(252))
    sharpe = annual_return / annual_vol if annual_vol > 0 else 0
    max_dd = float(np.min(cumulative / np.maximum.accumulate(cumulative) - 1))
    sortino_downside = np.std(port_returns[port_returns < 0]) * np.sqrt(252)
    sortino = annual_return / sortino_downside if sortino_downside > 0 else 0

    # Monte Carlo VaR
    var_results = run_monte_carlo_var(port_returns, num_simulations=10000)

    # GARCH volatility forecast
    garch_results = fit_garch_model(port_returns)

    return {
        "holdings": {t: {"weight": w, "ticker": t} for t, w in holdings.items()},
        "performance": {
            "annual_return": round(annual_return * 100, 2),
            "annual_volatility": round(annual_vol * 100, 2),
            "sharpe_ratio": round(sharpe, 3),
            "sortino_ratio": round(sortino, 3),
            "max_drawdown": round(max_dd * 100, 2),
        },
        "cumulative_returns": cumulative.tolist(),
        "var": var_results,
        "garch": garch_results,
    }
