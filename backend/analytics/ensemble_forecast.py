"""
Ensemble Time Series Forecasting (ARIMA + Neural Network).

Combines a lightweight AR / ARIMA model with an MLP regressor to
produce a blended multi-step return forecast.  Falls back gracefully
when optional dependencies (statsmodels, sklearn) are unavailable.
"""

from __future__ import annotations

import numpy as np


def run_ensemble_forecast(
    returns: np.ndarray,
    horizon: int = 30,
) -> dict:
    """
    Generate an ensemble return forecast over *horizon* trading days.

    The ensemble blends:
    * **ARIMA component** — statsmodels ARIMA(5,1,0) when available,
      otherwise a numpy-based AR(5) fit.
    * **Neural-network component** — sklearn ``MLPRegressor`` acting
      as a lightweight non-linear model.  When sklearn is unavailable
      the NN weight falls entirely to the AR component.

    Args:
        returns: Array of daily log (or simple) returns.
        horizon: Number of trading days to forecast.

    Returns:
        Dict with per-model and ensemble forecasts, direction labels,
        confidence, and model-agreement flag.
    """
    returns = np.asarray(returns, dtype=float)

    if len(returns) < 60:
        return {"error": "Need >= 60 returns for ensemble forecast."}

    # Remove NaN / Inf
    mask = np.isfinite(returns)
    if mask.sum() < 60:
        return {"error": "Too many NaN/Inf values; need >= 60 finite returns."}
    returns = returns[mask]

    # ------------------------------------------------------------------
    # 1. ARIMA component
    # ------------------------------------------------------------------
    arima_cum_ret = _arima_forecast(returns, horizon)

    # ------------------------------------------------------------------
    # 2. Neural-network component
    # ------------------------------------------------------------------
    nn_cum_ret = _nn_forecast(returns, horizon)

    # ------------------------------------------------------------------
    # 3. Ensemble (equal weight)
    # ------------------------------------------------------------------
    w_arima = 0.5
    w_nn = 0.5

    # If NN returned None (sklearn missing), 100 % ARIMA
    if nn_cum_ret is None:
        nn_cum_ret = arima_cum_ret  # placeholder for output
        w_arima = 1.0
        w_nn = 0.0

    ensemble_ret = w_arima * arima_cum_ret + w_nn * nn_cum_ret

    hist_vol = float(np.std(returns[-60:])) * np.sqrt(horizon)
    hist_vol = max(hist_vol, 1e-8)
    confidence = float(np.clip(abs(ensemble_ret) / hist_vol, 0, 1))

    def _dir_label(x: float) -> str:
        return "Bullish" if x >= 0 else "Bearish"

    arima_dir = _dir_label(arima_cum_ret)
    nn_dir = _dir_label(nn_cum_ret)
    ensemble_dir = _dir_label(ensemble_ret)

    return {
        "arima_direction": arima_dir,
        "arima_return_pct": round(float(arima_cum_ret) * 100, 3),
        "nn_direction": nn_dir,
        "nn_return_pct": round(float(nn_cum_ret) * 100, 3),
        "ensemble_direction": ensemble_dir,
        "ensemble_return_pct": round(float(ensemble_ret) * 100, 3),
        "ensemble_confidence": round(confidence, 3),
        "forecast_horizon_days": horizon,
        "model_agreement": arima_dir == nn_dir,
    }


# ------------------------------------------------------------------
# Private helpers
# ------------------------------------------------------------------

def _arima_forecast(returns: np.ndarray, horizon: int) -> float:
    """
    Forecast cumulative return using ARIMA(5,1,0) via statsmodels.

    Falls back to a pure numpy AR(5) when statsmodels is not installed.
    """
    try:
        return _arima_statsmodels(returns, horizon)
    except (ImportError, Exception):
        return _ar5_numpy(returns, horizon)


def _arima_statsmodels(returns: np.ndarray, horizon: int) -> float:
    """ARIMA(5,1,0) via statsmodels."""
    from statsmodels.tsa.arima.model import ARIMA

    model = ARIMA(returns, order=(5, 1, 0))
    fitted = model.fit()
    fcast = fitted.forecast(steps=horizon)
    return float(np.sum(fcast))


def _ar5_numpy(returns: np.ndarray, horizon: int) -> float:
    """
    Simple AR(5) implemented with numpy least-squares.

    Constructs a Toeplitz-style lagged matrix and solves the normal
    equations, then iteratively forecasts.
    """
    p = 5
    n = len(returns)
    if n < p + 2:
        return float(np.mean(returns)) * horizon

    # Build lagged features
    X = np.column_stack([returns[p - 1 - i : n - 1 - i] for i in range(p)])
    y = returns[p:]

    # OLS via pseudo-inverse
    try:
        coeffs, *_ = np.linalg.lstsq(X, y, rcond=None)
    except np.linalg.LinAlgError:
        return float(np.mean(returns)) * horizon

    # Iterative forecast
    last_vals = list(returns[-p:])
    cum = 0.0
    for _ in range(horizon):
        pred = float(np.dot(coeffs, last_vals[-p:]))
        cum += pred
        last_vals.append(pred)

    return cum


def _nn_forecast(returns: np.ndarray, horizon: int) -> float | None:
    """
    Forecast cumulative return using an MLP regressor from sklearn.

    Returns *None* when sklearn is unavailable so the caller can
    adjust ensemble weights.
    """
    try:
        from sklearn.neural_network import MLPRegressor
        from sklearn.preprocessing import StandardScaler
    except ImportError:
        return None

    # Feature engineering: 5 lags, 10d & 20d rolling mean, 10d rolling vol
    p = 5
    rm10 = 10
    rm20 = 20
    min_hist = max(p, rm20) + 1

    if len(returns) < min_hist + 20:
        # Not enough data for meaningful NN training
        return float(np.mean(returns)) * horizon

    # Build feature matrix
    features = []
    targets = []
    for t in range(rm20, len(returns) - 1):
        row = list(returns[t - p : t])               # 5 lags
        row.append(float(np.mean(returns[t - rm10 : t])))  # 10d mean
        row.append(float(np.mean(returns[t - rm20 : t])))  # 20d mean
        row.append(float(np.std(returns[t - rm10 : t])))   # 10d vol
        features.append(row)
        targets.append(returns[t])

    X = np.array(features)
    y = np.array(targets)

    if len(X) < 30:
        return float(np.mean(returns)) * horizon

    # Scale
    scaler_x = StandardScaler().fit(X)
    scaler_y = StandardScaler().fit(y.reshape(-1, 1))
    X_s = scaler_x.transform(X)
    y_s = scaler_y.transform(y.reshape(-1, 1)).ravel()

    mlp = MLPRegressor(
        hidden_layer_sizes=(32, 16),
        activation="relu",
        max_iter=300,
        early_stopping=True,
        validation_fraction=0.15,
        random_state=42,
        n_iter_no_change=15,
    )
    mlp.fit(X_s, y_s)

    # Iterative multi-step forecast
    last_returns = list(returns[-(rm20 + p):])
    cum = 0.0
    for _ in range(horizon):
        lr = last_returns
        idx = len(lr)
        row = list(lr[idx - p : idx])
        row.append(float(np.mean(lr[idx - rm10 : idx])))
        row.append(float(np.mean(lr[idx - rm20 : idx])))
        row.append(float(np.std(lr[idx - rm10 : idx])))
        row_arr = scaler_x.transform(np.array(row).reshape(1, -1))
        pred_s = mlp.predict(row_arr)
        pred = float(scaler_y.inverse_transform(pred_s.reshape(-1, 1))[0, 0])
        cum += pred
        last_returns.append(pred)

    return cum
