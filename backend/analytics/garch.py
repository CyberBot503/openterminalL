"""
GARCH(1,1) volatility model.

Captures volatility clustering in financial returns for
stress testing and forward volatility forecasting.
"""

from __future__ import annotations

import numpy as np


def fit_garch_model(
    returns: np.ndarray,
    forecast_horizon: int = 10,
) -> dict:
    """
    Fit a GARCH(1,1) model and forecast volatility.

    Tries to use the `arch` library if available, otherwise falls back
    to a simple EWMA volatility estimate.

    Args:
        returns: Array of portfolio returns.
        forecast_horizon: Number of days to forecast.

    Returns:
        Dict with model parameters, fitted volatility, and forecasts.
    """
    if len(returns) < 50:
        return {"error": "Insufficient data for GARCH model (need 50+ returns)."}

    try:
        return _fit_arch_garch(returns, forecast_horizon)
    except ImportError:
        return _fit_ewma_fallback(returns, forecast_horizon)


def _fit_arch_garch(returns: np.ndarray, forecast_horizon: int) -> dict:
    """Fit GARCH(1,1) using the arch library."""
    from arch import arch_model

    # Scale returns to percentage for numerical stability
    scaled = returns * 100

    model = arch_model(scaled, vol="Garch", p=1, q=1, mean="Constant", dist="Normal")
    result = model.fit(disp="off", show_warning=False)

    # Extract parameters
    params = {
        "omega": round(float(result.params.get("omega", 0)), 6),
        "alpha": round(float(result.params.get("alpha[1]", 0)), 6),
        "beta": round(float(result.params.get("beta[1]", 0)), 6),
        "mu": round(float(result.params.get("mu", 0)), 6),
    }

    # Persistence: alpha + beta (should be < 1 for stationarity)
    persistence = params["alpha"] + params["beta"]

    # Conditional volatility (fitted)
    cond_vol = result.conditional_volatility.tolist()

    # Forecast
    forecast = result.forecast(horizon=forecast_horizon)
    forecast_var = forecast.variance.values[-1].tolist()
    forecast_vol = [round(float(np.sqrt(v)), 4) for v in forecast_var]

    # Annualized current vol
    current_vol = cond_vol[-1] if cond_vol else 0
    annual_vol = current_vol * np.sqrt(252) / 100  # back to decimal

    return {
        "model": "GARCH(1,1)",
        "params": params,
        "persistence": round(persistence, 4),
        "current_daily_vol": round(current_vol / 100, 6),
        "annualized_vol": round(float(annual_vol) * 100, 2),
        "forecast_vol": forecast_vol,
        "forecast_horizon": forecast_horizon,
        "conditional_volatility": cond_vol[-60:],  # last 60 days
        "log_likelihood": round(float(result.loglikelihood), 2),
        "aic": round(float(result.aic), 2),
        "bic": round(float(result.bic), 2),
    }


def _fit_ewma_fallback(returns: np.ndarray, forecast_horizon: int) -> dict:
    """Fallback EWMA volatility when arch library is unavailable."""
    lam = 0.94  # RiskMetrics lambda

    var = np.zeros(len(returns))
    var[0] = np.var(returns[:20]) if len(returns) >= 20 else np.var(returns)

    for t in range(1, len(returns)):
        var[t] = lam * var[t - 1] + (1 - lam) * returns[t - 1] ** 2

    vol = np.sqrt(var)

    # Simple forecast: assume vol stays at last level
    last_var = var[-1]
    forecast_vol = [round(float(np.sqrt(last_var)) * 100, 4)] * forecast_horizon

    return {
        "model": "EWMA (fallback — install `arch` for full GARCH)",
        "params": {"lambda": lam},
        "persistence": lam,
        "current_daily_vol": round(float(vol[-1]), 6),
        "annualized_vol": round(float(vol[-1] * np.sqrt(252)) * 100, 2),
        "forecast_vol": forecast_vol,
        "forecast_horizon": forecast_horizon,
        "conditional_volatility": (vol[-60:] * 100).tolist(),
    }
