"""
OTM Options Anomaly Detection.

Detects unusual open-interest concentrations in out-of-the-money
options to identify potential hedging or speculative positioning.
Falls back to synthetic chain generation when live data is unavailable.
"""

from __future__ import annotations

import numpy as np


def detect_otm_anomalies(
    options_chain: list[dict] | None,
    current_price: float,
    historical_oi: dict | None = None,
) -> dict:
    """
    Identify anomalous OTM option open-interest patterns.

    Args:
        options_chain: List of option contract dicts with keys:
                       strike, type ("call"/"put"), oi, volume, iv, delta.
                       Pass *None* to use a synthetic chain.
        current_price: Current underlying price.
        historical_oi: Optional dict mapping delta_bucket -> list of
                       historical OI readings for z-score calculation.

    Returns:
        Dict with anomaly list, aggregate OI stats, anomaly score,
        and directional signal.
    """
    if current_price <= 0:
        return {"error": "current_price must be positive."}

    if options_chain is None:
        options_chain = _generate_synthetic_chain(current_price)

    if not options_chain:
        return {"error": "Empty options chain."}

    # ----------------------------------------------------------------
    # 1. Bucket contracts by delta
    # ----------------------------------------------------------------
    buckets: dict[str, list[dict]] = {
        "5d_call": [],
        "10d_put": [],
        "25d_call": [],
        "25d_put": [],
        "atm": [],
        "other": [],
    }

    for c in options_chain:
        delta = abs(c.get("delta", 0.5))
        ctype = c.get("type", "call").lower()
        if delta <= 0.10 and ctype == "call":
            buckets["5d_call"].append(c)
        elif delta <= 0.15 and ctype == "put":
            buckets["10d_put"].append(c)
        elif 0.20 <= delta <= 0.35 and ctype == "call":
            buckets["25d_call"].append(c)
        elif 0.20 <= delta <= 0.35 and ctype == "put":
            buckets["25d_put"].append(c)
        elif 0.40 <= delta <= 0.60:
            buckets["atm"].append(c)
        else:
            buckets["other"].append(c)

    # ----------------------------------------------------------------
    # 2. Compute OI z-scores per bucket
    # ----------------------------------------------------------------
    bucket_oi: dict[str, int] = {}
    for bname, contracts in buckets.items():
        bucket_oi[bname] = sum(int(c.get("oi", 0)) for c in contracts)

    # Historical baselines (use provided or fall back to cross-bucket stats)
    oi_values = np.array([v for v in bucket_oi.values() if v > 0], dtype=float)
    if len(oi_values) < 2:
        global_mean = float(np.mean(oi_values)) if len(oi_values) else 1.0
        global_std = max(float(global_mean * 0.5), 1.0)
    else:
        global_mean = float(np.mean(oi_values))
        global_std = max(float(np.std(oi_values)), 1.0)

    bucket_zscores: dict[str, float] = {}
    for bname, oi_total in bucket_oi.items():
        if historical_oi and bname in historical_oi:
            hist = np.array(historical_oi[bname], dtype=float)
            h_mean = float(np.mean(hist)) if len(hist) else global_mean
            h_std = float(np.std(hist)) if len(hist) > 1 else global_std
            h_std = max(h_std, 1.0)
        else:
            h_mean = global_mean
            h_std = global_std
        bucket_zscores[bname] = (oi_total - h_mean) / h_std

    # ----------------------------------------------------------------
    # 3. Detect spikes (z > 2)
    # ----------------------------------------------------------------
    anomalies: list[dict] = []
    for bname, contracts in buckets.items():
        zscore = bucket_zscores.get(bname, 0.0)
        if zscore > 2.0:
            representative = max(contracts, key=lambda c: c.get("oi", 0)) if contracts else {}
            anomalies.append({
                "strike": representative.get("strike", 0.0),
                "delta_bucket": bname,
                "oi": bucket_oi[bname],
                "oi_zscore": round(zscore, 2),
                "type": representative.get("type", "unknown"),
            })

    # ----------------------------------------------------------------
    # 4. Aggregate OTM metrics
    # ----------------------------------------------------------------
    otm_call_oi = bucket_oi.get("5d_call", 0) + bucket_oi.get("25d_call", 0)
    otm_put_oi = bucket_oi.get("10d_put", 0) + bucket_oi.get("25d_put", 0)

    total_oi = otm_call_oi + otm_put_oi
    put_call_oi_ratio = (otm_put_oi / otm_call_oi) if otm_call_oi > 0 else 0.0

    otm_call_zscore = max(
        bucket_zscores.get("5d_call", 0.0),
        bucket_zscores.get("25d_call", 0.0),
    )
    otm_put_zscore = max(
        bucket_zscores.get("10d_put", 0.0),
        bucket_zscores.get("25d_put", 0.0),
    )

    # ----------------------------------------------------------------
    # 5. Anomaly score (0–100) and directional signal
    # ----------------------------------------------------------------
    raw_score = max(otm_call_zscore, otm_put_zscore) * 25.0
    anomaly_score = float(np.clip(raw_score, 0, 100))

    if otm_call_zscore > 2.0 and otm_call_zscore > otm_put_zscore:
        signal = "Bullish Positioning"
    elif otm_put_zscore > 2.0 and otm_put_zscore > otm_call_zscore:
        signal = "Bearish Hedging"
    else:
        signal = "Normal"

    return {
        "anomalies": anomalies,
        "otm_call_oi_total": int(otm_call_oi),
        "otm_put_oi_total": int(otm_put_oi),
        "put_call_oi_ratio": round(put_call_oi_ratio, 3),
        "otm_call_oi_zscore": round(otm_call_zscore, 2),
        "otm_put_oi_zscore": round(otm_put_zscore, 2),
        "anomaly_score": round(anomaly_score, 1),
        "signal": signal,
    }


# ------------------------------------------------------------------
# Synthetic chain generation
# ------------------------------------------------------------------

def _generate_synthetic_chain(
    current_price: float,
    num_strikes: int = 20,
    rng_seed: int | None = None,
) -> list[dict]:
    """
    Build a realistic-looking synthetic options chain around *current_price*.

    With ~30 % probability an anomaly is injected into OTM calls or puts
    to demonstrate detection capability.
    """
    rng = np.random.default_rng(rng_seed)

    strike_step = current_price * 0.025  # 2.5 % spacing
    strikes = np.array(
        [current_price + (i - num_strikes // 2) * strike_step for i in range(num_strikes)]
    )

    chain: list[dict] = []
    for s in strikes:
        moneyness = (s - current_price) / current_price
        # Base IV smile (simplified)
        iv = 0.25 + 0.3 * moneyness ** 2

        for ctype in ("call", "put"):
            if ctype == "call":
                delta = float(np.clip(0.5 - moneyness * 2.0, 0.01, 0.99))
            else:
                delta = float(np.clip(0.5 + moneyness * 2.0, 0.01, 0.99))

            # OI decays away from ATM
            base_oi = int(max(500, 5000 * np.exp(-4 * moneyness ** 2)))
            oi = int(rng.poisson(base_oi))
            vol = int(rng.poisson(max(50, oi // 5)))

            chain.append({
                "strike": round(float(s), 2),
                "type": ctype,
                "oi": oi,
                "volume": vol,
                "iv": round(float(iv), 4),
                "delta": round(delta, 4),
            })

    # Inject anomaly with 30 % probability
    if rng.random() < 0.30:
        otm_candidates = [
            c for c in chain
            if (c["type"] == "call" and c["delta"] < 0.10)
            or (c["type"] == "put" and c["delta"] < 0.15)
        ]
        if otm_candidates:
            target = rng.choice(otm_candidates)
            target["oi"] = int(target["oi"] * rng.uniform(5, 12))

    return chain
