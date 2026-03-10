"""
Backtesting: BTST command.

Strategy simulation with genetic algorithm parameter optimization.
"""

from __future__ import annotations

import numpy as np
from openbb import obb

from commands.registry import register, ParsedCommand
from analytics.genetic_algo import optimize_strategy


def _to_records(result) -> list[dict]:
    try:
        df = result.to_df().reset_index()
        for col in df.select_dtypes(include=["datetime64", "datetimetz"]).columns:
            df[col] = df[col].astype(str)
        return df.to_dict(orient="records")
    except Exception:
        return []


@register("BTST", view="Backtester")
async def btst_handler(cmd: ParsedCommand) -> dict:
    """
    Backtest a trading strategy.

    Default strategy: SMA crossover (fast/slow moving average).
    Uses genetic algorithm to optimize parameters.
    """
    ticker = cmd.ticker or "SPY"

    # Fetch historical data
    prices = obb.equity.price.historical(ticker, period="5y")
    df = prices.to_df()

    if "close" not in df.columns:
        raise ValueError(f"No price data available for {ticker}")

    close = df["close"].values

    # Run genetic algorithm to find optimal SMA crossover params
    best_params, best_fitness, generations = optimize_strategy(close)

    fast_period = int(best_params[0])
    slow_period = int(best_params[1])

    # Run backtest with optimal parameters
    signals = _sma_crossover_signals(close, fast_period, slow_period)
    returns = np.diff(close) / close[:-1]
    strategy_returns = signals[:-1] * returns

    cumulative_market = (1 + returns).cumprod()
    cumulative_strategy = (1 + strategy_returns).cumprod()

    # Trade log
    trades = _extract_trades(signals, close, df.index if hasattr(df, "index") else range(len(close)))

    # Performance metrics
    total_return = float(cumulative_strategy[-1] - 1) if len(cumulative_strategy) > 0 else 0
    annual_return = float((1 + total_return) ** (252 / len(returns)) - 1) if len(returns) > 0 else 0
    annual_vol = float(np.std(strategy_returns) * np.sqrt(252))
    sharpe = annual_return / annual_vol if annual_vol > 0 else 0
    win_rate = float(np.sum(strategy_returns > 0) / np.sum(signals[:-1] != 0)) if np.sum(signals[:-1] != 0) > 0 else 0
    max_dd = _max_drawdown(cumulative_strategy)

    return {
        "ticker": ticker,
        "strategy": "SMA Crossover",
        "optimized_params": {
            "fast_period": fast_period,
            "slow_period": slow_period,
        },
        "performance": {
            "total_return": round(total_return * 100, 2),
            "annual_return": round(annual_return * 100, 2),
            "annual_volatility": round(annual_vol * 100, 2),
            "sharpe_ratio": round(sharpe, 3),
            "win_rate": round(win_rate * 100, 2),
            "max_drawdown": round(max_dd * 100, 2),
            "num_trades": len(trades),
        },
        "equity_curve": cumulative_strategy.tolist(),
        "benchmark_curve": cumulative_market.tolist(),
        "trades": trades[:200],
        "optimization": {
            "generations": generations,
            "best_fitness": round(best_fitness, 4),
        },
    }


def _sma_crossover_signals(close: np.ndarray, fast: int, slow: int) -> np.ndarray:
    """Generate SMA crossover signals: 1 = long, 0 = flat."""
    signals = np.zeros(len(close))
    if fast >= slow or slow >= len(close):
        return signals

    fast_sma = np.convolve(close, np.ones(fast) / fast, mode="valid")
    slow_sma = np.convolve(close, np.ones(slow) / slow, mode="valid")

    min_len = min(len(fast_sma), len(slow_sma))
    offset = len(close) - min_len

    for i in range(min_len):
        signals[offset + i] = 1.0 if fast_sma[-(min_len - i)] > slow_sma[-(min_len - i)] else 0.0

    return signals


def _extract_trades(signals: np.ndarray, close: np.ndarray, index) -> list[dict]:
    """Extract trade entries/exits from signal array."""
    trades = []
    in_trade = False
    entry_price = 0
    entry_idx = 0

    for i in range(1, len(signals)):
        if signals[i] == 1 and signals[i - 1] == 0:
            in_trade = True
            entry_price = close[i]
            entry_idx = i
        elif signals[i] == 0 and signals[i - 1] == 1 and in_trade:
            exit_price = close[i]
            pnl = (exit_price - entry_price) / entry_price
            trades.append({
                "entry_idx": int(entry_idx),
                "exit_idx": int(i),
                "entry_price": round(float(entry_price), 2),
                "exit_price": round(float(exit_price), 2),
                "pnl_pct": round(float(pnl * 100), 2),
            })
            in_trade = False

    return trades


def _max_drawdown(cumulative: np.ndarray) -> float:
    peak = np.maximum.accumulate(cumulative)
    dd = (cumulative - peak) / peak
    return float(np.min(dd))
