"""
Bayesian earnings revision tracker.

Applies Bayesian updating to analyst earnings estimates,
tracking how consensus shifts over time and computing
posterior probabilities for earnings outcomes.
"""

from __future__ import annotations

import numpy as np


def bayesian_revision_tracker(
    estimates: list[dict],
    prior_mean: float | None = None,
    prior_std: float | None = None,
) -> dict:
    """
    Track earnings estimate revisions using Bayesian updating.

    Each new analyst estimate updates the posterior distribution
    of expected earnings.

    Args:
        estimates: List of dicts with keys: "analyst", "estimate", "date".
                   Ordered chronologically.
        prior_mean: Initial prior mean (default: first estimate).
        prior_std: Initial prior uncertainty (default: 20% of prior_mean).

    Returns:
        Dict with posterior distribution, revision history, and signals.
    """
    if not estimates:
        return {"error": "No estimates provided."}

    # Extract estimate values
    values = [float(e["estimate"]) for e in estimates if e.get("estimate") is not None]

    if not values:
        return {"error": "No valid estimate values."}

    # Initialize prior
    if prior_mean is None:
        prior_mean = values[0]
    if prior_std is None:
        prior_std = abs(prior_mean) * 0.20 if prior_mean != 0 else 1.0

    # Observation noise (analyst estimate uncertainty)
    obs_std = np.std(values) if len(values) > 1 else prior_std

    # Sequential Bayesian updating (conjugate normal-normal)
    posterior_mean = prior_mean
    posterior_var = prior_std ** 2
    revision_history = []

    for i, est in enumerate(estimates):
        val = est.get("estimate")
        if val is None:
            continue
        val = float(val)

        # Update: posterior = weighted combination of prior and observation
        obs_var = obs_std ** 2
        new_var = 1.0 / (1.0 / posterior_var + 1.0 / obs_var)
        new_mean = new_var * (posterior_mean / posterior_var + val / obs_var)

        # Track revision
        revision = {
            "step": i,
            "analyst": est.get("analyst", f"Analyst_{i}"),
            "date": est.get("date", ""),
            "estimate": val,
            "prior_mean": round(posterior_mean, 4),
            "posterior_mean": round(new_mean, 4),
            "posterior_std": round(float(np.sqrt(new_var)), 4),
            "revision_direction": "up" if new_mean > posterior_mean else "down",
            "revision_magnitude": round(abs(new_mean - posterior_mean), 4),
        }
        revision_history.append(revision)

        posterior_mean = new_mean
        posterior_var = new_var

    posterior_std = float(np.sqrt(posterior_var))

    # Compute probability ranges
    probs = {
        "beat_consensus": round(float(1 - _normal_cdf(np.mean(values), posterior_mean, posterior_std)), 4),
        "within_5pct": round(float(
            _normal_cdf(posterior_mean * 1.05, posterior_mean, posterior_std)
            - _normal_cdf(posterior_mean * 0.95, posterior_mean, posterior_std)
        ), 4),
    }

    # Momentum signal: are recent revisions trending up or down?
    recent = revision_history[-5:] if len(revision_history) >= 5 else revision_history
    up_revisions = sum(1 for r in recent if r["revision_direction"] == "up")
    momentum = "bullish" if up_revisions > len(recent) / 2 else "bearish" if up_revisions < len(recent) / 2 else "neutral"

    return {
        "posterior_mean": round(posterior_mean, 4),
        "posterior_std": round(posterior_std, 4),
        "consensus_mean": round(float(np.mean(values)), 4),
        "consensus_median": round(float(np.median(values)), 4),
        "num_estimates": len(values),
        "revision_history": revision_history,
        "probabilities": probs,
        "momentum": momentum,
        "confidence_interval_95": [
            round(posterior_mean - 1.96 * posterior_std, 4),
            round(posterior_mean + 1.96 * posterior_std, 4),
        ],
    }


def _normal_cdf(x: float, mean: float, std: float) -> float:
    """Standard normal CDF approximation."""
    if std <= 0:
        return 1.0 if x >= mean else 0.0
    z = (x - mean) / std
    # Abramowitz and Stegun approximation
    t = 1.0 / (1.0 + 0.2316419 * abs(z))
    d = 0.3989422804014327  # 1/sqrt(2*pi)
    p = d * np.exp(-z * z / 2.0) * (
        t * (0.319381530 + t * (-0.356563782 + t * (1.781477937 + t * (-1.821255978 + t * 1.330274429))))
    )
    return float(1.0 - p) if z > 0 else float(p)
