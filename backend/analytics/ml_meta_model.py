"""
Layer 10 — Multi-Factor ML Meta-Model.

Combines features from Layers 2-9 into a gradient boosting
classifier to predict 30-day forward return direction.
Uses LightGBM with fallback to sklearn GradientBoostingClassifier.
"""
from __future__ import annotations

import numpy as np

try:
    import lightgbm as lgb
    HAS_LIGHTGBM = True
except (ImportError, OSError):
    HAS_LIGHTGBM = False

try:
    import shap
    HAS_SHAP = True
except (ImportError, OSError):
    HAS_SHAP = False

from sklearn.ensemble import GradientBoostingClassifier


def run_ml_meta_model(
    features: dict,
    stochastic_up_prob: float = 0.5,
    blend_weight_stochastic: float = 0.6,
) -> dict:
    """
    ML meta-model that combines quantitative layer outputs.

    Args:
        features: Dict of features from layers 2-9, including:
            - regime_score (float): from Layer 3
            - hurst (float): from Layer 3
            - factor_r_squared (float): from Layer 2
            - heston_median_return (float): from Layer 4
            - surface_divergence (float): from Layer 5
            - tail_var_99 (float): from Layer 6
            - squeeze_instability (float): from Layer 7
            - catalyst_upside_prob (float): from Layer 8
            - avg_correlation (float): from Layer 9
            - momentum_20d (float): computed
            - vol_regime (float): computed
        stochastic_up_prob: Up probability from stochastic models (Heston/MC).
        blend_weight_stochastic: Weight for stochastic vs ML (default 60/40).

    Returns:
        Dict with ML probability, blended probability, feature importance.
    """
    feature_names = [
        "regime_score", "hurst", "factor_r_squared",
        "heston_median_return", "surface_divergence",
        "tail_var_99", "squeeze_instability", "catalyst_upside_prob",
        "avg_correlation", "momentum_20d", "vol_regime",
    ]

    # Build feature vector with defaults
    X = np.array([[
        features.get("regime_score", 2.5),
        features.get("hurst", 0.5),
        features.get("factor_r_squared", 0.3),
        features.get("heston_median_return", 0.0),
        features.get("surface_divergence", 0.3),
        features.get("tail_var_99", -0.03),
        features.get("squeeze_instability", 30.0),
        features.get("catalyst_upside_prob", 0.5),
        features.get("avg_correlation", 0.5),
        features.get("momentum_20d", 0.0),
        features.get("vol_regime", 0.2),
    ]])

    # --- Train on synthetic calibration data ---
    ml_prob, feature_importance, shap_analysis = _train_and_predict(X, feature_names)

    # --- Blend stochastic + ML ---
    blend_weight_ml = 1.0 - blend_weight_stochastic
    blended = blend_weight_stochastic * stochastic_up_prob + blend_weight_ml * ml_prob

    # --- Signal interpretation ---
    if blended > 0.65:
        signal = "Bullish"
    elif blended > 0.55:
        signal = "Mildly Bullish"
    elif blended > 0.45:
        signal = "Neutral"
    elif blended > 0.35:
        signal = "Mildly Bearish"
    else:
        signal = "Bearish"

    return {
        "ml_up_probability_30d": round(float(ml_prob), 4),
        "stochastic_up_probability": round(stochastic_up_prob, 4),
        "blended_probability": round(float(blended), 4),
        "blend_weights": {
            "stochastic": blend_weight_stochastic,
            "ml": blend_weight_ml,
        },
        "signal": signal,
        "feature_importance": feature_importance,
        "model_type": "LightGBM" if HAS_LIGHTGBM else "GradientBoosting",
        "shap_analysis": shap_analysis,
    }


def _train_and_predict(
    X: np.ndarray, feature_names: list[str],
) -> tuple[float, dict, dict]:
    """
    Train on synthetic calibration data and predict.

    In production this would use historical data. For now we use
    a synthetic dataset that encodes reasonable relationships
    (e.g., high regime score + positive momentum -> bullish).

    Returns:
        Tuple of (probability, feature_importance dict, shap_analysis dict).
    """
    rng = np.random.default_rng(seed=42)
    n_synthetic = 500
    n_features = X.shape[1]

    # Generate synthetic training data with realistic relationships
    X_train = rng.normal(0, 1, (n_synthetic, n_features))

    # Encode signal: higher regime, hurst, momentum → more likely up
    signal = (
        0.25 * X_train[:, 0]      # regime_score
        + 0.15 * X_train[:, 1]    # hurst
        + 0.10 * X_train[:, 2]    # factor_r_squared
        + 0.15 * X_train[:, 3]    # heston_median_return
        - 0.10 * X_train[:, 4]    # surface_divergence (higher = more uncertain)
        + 0.05 * X_train[:, 5]    # tail_var_99
        - 0.05 * X_train[:, 6]    # squeeze_instability (higher = more risk)
        + 0.10 * X_train[:, 7]    # catalyst_upside
        - 0.05 * X_train[:, 8]    # correlation (higher = less diversified)
        + 0.20 * X_train[:, 9]    # momentum
        - 0.05 * X_train[:, 10]   # vol_regime
    )
    noise = rng.normal(0, 0.3, n_synthetic)
    y_train = (signal + noise > 0).astype(int)

    # Normalize training features
    X_mean = X_train.mean(axis=0)
    X_std = X_train.std(axis=0)
    X_std[X_std == 0] = 1.0
    X_train_norm = (X_train - X_mean) / X_std

    # Normalize input
    X_norm = (X - X_mean) / X_std

    if HAS_LIGHTGBM:
        model = lgb.LGBMClassifier(
            n_estimators=100,
            max_depth=4,
            learning_rate=0.1,
            num_leaves=15,
            verbose=-1,
            random_state=42,
        )
        model.fit(X_train_norm, y_train)
        prob = float(model.predict_proba(X_norm)[0, 1])
        importances = model.feature_importances_
    else:
        model = GradientBoostingClassifier(
            n_estimators=100,
            max_depth=4,
            learning_rate=0.1,
            random_state=42,
        )
        model.fit(X_train_norm, y_train)
        prob = float(model.predict_proba(X_norm)[0, 1])
        importances = model.feature_importances_

    # Build importance dict
    total_imp = float(np.sum(importances))
    feature_importance = {}
    if total_imp > 0:
        for i, name in enumerate(feature_names):
            feature_importance[name] = round(float(importances[i] / total_imp), 4)

    # --- SHAP analysis (Pro-tier) ---
    shap_analysis: dict = {"available": False}
    if HAS_SHAP:
        try:
            explainer = shap.TreeExplainer(model)
            shap_vals = explainer.shap_values(X_norm)

            # For binary classifiers, shap_values may return a list
            # [class_0_shap, class_1_shap]. We want class-1 (up) values.
            if isinstance(shap_vals, list):
                sv = shap_vals[1][0]  # class 1, first (only) sample
            else:
                sv = shap_vals[0]  # single array, first sample

            # Map feature names to SHAP values
            shap_dict: dict[str, float] = {}
            for i, name in enumerate(feature_names):
                shap_dict[name] = round(float(sv[i]), 4)

            # Sort by absolute SHAP value descending
            sorted_features = sorted(
                shap_dict.items(), key=lambda kv: abs(kv[1]), reverse=True,
            )
            top_drivers = [name for name, _ in sorted_features[:3]]

            # Separate bullish (positive SHAP) and bearish (negative SHAP) drivers
            bullish_drivers = [
                name for name, val in sorted_features if val > 0
            ]
            bearish_drivers = [
                name for name, val in sorted_features if val < 0
            ]

            shap_analysis = {
                "available": True,
                "shap_values": shap_dict,
                "top_drivers": top_drivers,
                "direction_drivers": {
                    "bullish_drivers": bullish_drivers,
                    "bearish_drivers": bearish_drivers,
                },
            }
        except Exception:
            # If SHAP computation fails for any reason, degrade gracefully
            shap_analysis = {"available": False}

    return prob, feature_importance, shap_analysis
