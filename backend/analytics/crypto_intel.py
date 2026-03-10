"""
Ultra Layer — Crypto Intelligence Module.

Provides crypto-specific analytics: on-chain metrics proxy,
exchange flow estimation, whale activity detection, and
cross-crypto correlation analysis.
"""

import numpy as np


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

CRYPTO_TICKERS = {
    "BTC", "ETH", "SOL", "ADA", "DOT", "AVAX", "MATIC", "LINK", "UNI",
    "ATOM", "XRP", "DOGE", "SHIB", "LTC", "BCH", "BNB", "FTM", "NEAR",
    "ALGO", "ICP", "FIL", "APT", "ARB", "OP", "SUI", "SEI", "TIA",
    "BTC-USD", "ETH-USD", "SOL-USD", "ADA-USD", "DOT-USD", "AVAX-USD",
    "MATIC-USD", "LINK-USD", "UNI-USD", "ATOM-USD", "XRP-USD", "DOGE-USD",
    "SHIB-USD", "LTC-USD", "BCH-USD", "BNB-USD",
}

CRYPTO_ADJACENT_EQUITIES = {
    "COIN", "MSTR", "MARA", "RIOT", "CLSK", "HUT", "BITF", "HIVE",
    "SI", "SQ", "PYPL", "HOOD", "GLXY", "BTBT", "CIFR", "IREN",
}

# Annualized volatility thresholds (daily returns * sqrt(252))
VOL_THRESHOLDS = {
    "extreme": 1.50,   # > 150%
    "high": 0.80,      # > 80%
    "moderate": 0.40,  # > 40%
}

TRADING_DAYS = 252


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _is_crypto_related(ticker: str) -> dict:
    """Determine whether *ticker* is a native crypto asset or crypto-adjacent."""
    t = ticker.upper().strip()
    if t in CRYPTO_TICKERS:
        return {"is_crypto": True, "crypto_type": "native"}
    if t in CRYPTO_ADJACENT_EQUITIES:
        return {"is_crypto": True, "crypto_type": "adjacent_equity"}
    return {"is_crypto": False, "crypto_type": "none"}


def _volatility_regime(returns: np.ndarray) -> tuple:
    """Return (regime_label, annualized_vol)."""
    daily_vol = float(np.std(returns, ddof=1))
    ann_vol = daily_vol * np.sqrt(TRADING_DAYS)
    if ann_vol >= VOL_THRESHOLDS["extreme"]:
        regime = "extreme"
    elif ann_vol >= VOL_THRESHOLDS["high"]:
        regime = "high"
    elif ann_vol >= VOL_THRESHOLDS["moderate"]:
        regime = "moderate"
    else:
        regime = "low"
    return regime, round(ann_vol, 4)


def _exchange_flow_bias(volume: np.ndarray, returns: np.ndarray) -> tuple:
    """
    Estimate accumulation vs distribution from volume-price patterns.

    Uses On-Balance-Volume style logic: volume on up-days minus volume on
    down-days, normalised to an accumulation score 0-100.
    """
    if len(volume) < 2 or len(returns) < 2:
        return "neutral", 50.0

    min_len = min(len(volume), len(returns))
    vol = volume[-min_len:]
    ret = returns[-min_len:]

    up_volume = float(np.sum(vol[ret > 0]))
    down_volume = float(np.sum(vol[ret < 0]))
    total = up_volume + down_volume

    if total == 0:
        return "neutral", 50.0

    accumulation_ratio = up_volume / total  # 0-1
    accumulation_score = round(accumulation_ratio * 100, 2)

    if accumulation_score >= 60:
        bias = "accumulation"
    elif accumulation_score <= 40:
        bias = "distribution"
    else:
        bias = "neutral"

    return bias, accumulation_score


def _detect_whales(
    volume: np.ndarray,
    returns: np.ndarray,
    threshold_multiple: float = 3.0,
) -> tuple:
    """
    Detect whale-activity proxies: volume spikes >*threshold_multiple* x
    rolling average accompanied by meaningful price impact.

    Returns (list_of_detections, activity_level).
    """
    detections: list[dict] = []

    if len(volume) < 21:
        return detections, "low"

    # 20-day rolling mean for volume baseline
    window = 20
    for i in range(window, len(volume)):
        avg_vol = float(np.mean(volume[i - window : i]))
        if avg_vol == 0:
            continue
        ratio = float(volume[i]) / avg_vol
        if ratio >= threshold_multiple:
            price_impact = float(returns[i]) if i < len(returns) else 0.0
            detections.append(
                {
                    "index": int(i),
                    "volume_ratio": round(ratio, 2),
                    "price_impact": round(price_impact, 4),
                }
            )

    count = len(detections)
    if count >= 5:
        level = "high"
    elif count >= 2:
        level = "moderate"
    else:
        level = "low"

    return detections, level


def _crypto_momentum_score(returns: np.ndarray) -> float:
    """
    Compute a 0-100 momentum score from multi-horizon returns.

    Blends 7-day, 14-day, and 30-day cumulative returns, maps to 0-100
    via a sigmoid-like rescaling.
    """
    n = len(returns)
    horizons = [7, 14, 30]
    weights = [0.4, 0.35, 0.25]
    raw = 0.0
    for h, w in zip(horizons, weights):
        if n >= h:
            cum_ret = float(np.sum(returns[-h:]))
        else:
            cum_ret = float(np.sum(returns))
        raw += w * cum_ret

    # Sigmoid rescaling: score = 100 / (1 + exp(-k * raw))
    k = 20.0
    score = 100.0 / (1.0 + np.exp(-k * raw))
    return round(float(score), 2)


def _fear_greed_proxy(annualized_vol: float, momentum_score: float) -> tuple:
    """
    Derive a Fear/Greed label and value (0-100) from volatility and
    momentum.  High vol + low momentum = fear; low vol + high momentum =
    greed.
    """
    # Normalise vol to 0-100 (cap at 200% ann vol)
    vol_norm = min(annualized_vol / 2.0, 1.0) * 100.0
    # fear component rises with vol, greed component rises with momentum
    value = 0.4 * (100 - vol_norm) + 0.6 * momentum_score
    value = max(0.0, min(100.0, value))

    if value <= 20:
        label = "Extreme Fear"
    elif value <= 40:
        label = "Fear"
    elif value <= 60:
        label = "Neutral"
    elif value <= 80:
        label = "Greed"
    else:
        label = "Extreme Greed"

    return label, round(value, 2)


def _crypto_market_correlation(returns: np.ndarray) -> float:
    """
    Compute correlation between the asset and a *synthetic* crypto market
    factor.  The synthetic factor is constructed from the asset's own
    smoothed returns (proxy when we lack real-time index data).
    """
    if len(returns) < 10:
        return 0.0

    # Synthetic market factor: 5-day moving average of returns (smoothed)
    window = 5
    market_factor = np.convolve(returns, np.ones(window) / window, mode="valid")
    # Align lengths
    aligned_returns = returns[window - 1 :]
    min_len = min(len(aligned_returns), len(market_factor))
    if min_len < 5:
        return 0.0

    corr_matrix = np.corrcoef(aligned_returns[:min_len], market_factor[:min_len])
    corr = float(corr_matrix[0, 1])
    if np.isnan(corr):
        return 0.0
    return round(corr, 4)


def _overall_signal(
    momentum_score: float,
    accumulation_score: float,
    fear_greed_value: float,
    whale_activity_level: str,
) -> str:
    """Blend sub-signals into a single BULLISH / BEARISH / NEUTRAL label."""
    score = 0.0
    score += 0.35 * (momentum_score - 50)   # positive if bullish momentum
    score += 0.25 * (accumulation_score - 50)
    score += 0.25 * (fear_greed_value - 50)
    if whale_activity_level == "high":
        score += 5.0  # slight bullish tilt (smart money narrative)
    elif whale_activity_level == "moderate":
        score += 2.0

    if score > 10:
        return "BULLISH"
    elif score < -10:
        return "BEARISH"
    return "NEUTRAL"


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def analyze_crypto_intel(
    ticker: str,
    returns: np.ndarray,
    volume: np.ndarray,
    current_price: float,
) -> dict:
    """
    Run the full crypto-intelligence analysis for *ticker*.

    Parameters
    ----------
    ticker : str
        Asset ticker (e.g. ``"BTC-USD"``, ``"COIN"``).
    returns : np.ndarray
        Daily log or simple returns series.
    volume : np.ndarray
        Daily volume series (same length / alignment as *returns*).
    current_price : float
        Most recent price.

    Returns
    -------
    dict
        Comprehensive crypto-intel results.
    """
    returns = np.asarray(returns, dtype=float)
    volume = np.asarray(volume, dtype=float)

    # --- Crypto detection ---
    crypto_info = _is_crypto_related(ticker)

    # --- Volatility regime ---
    regime, ann_vol = _volatility_regime(returns)

    # --- Exchange flow bias ---
    flow_bias, accumulation_score = _exchange_flow_bias(volume, returns)

    # --- Whale detection ---
    whale_detections, whale_level = _detect_whales(volume, returns)

    # --- Momentum ---
    momentum = _crypto_momentum_score(returns)

    # --- Fear / Greed ---
    fg_label, fg_value = _fear_greed_proxy(ann_vol, momentum)

    # --- Crypto market correlation ---
    crypto_corr = _crypto_market_correlation(returns)

    # --- Overall signal ---
    signal = _overall_signal(momentum, accumulation_score, fg_value, whale_level)

    return {
        "is_crypto": crypto_info["is_crypto"],
        "crypto_type": crypto_info["crypto_type"],
        "volatility_regime": regime,
        "annualized_vol": ann_vol,
        "exchange_flow_bias": flow_bias,
        "accumulation_score": accumulation_score,
        "whale_detections": whale_detections,
        "whale_activity_level": whale_level,
        "crypto_momentum_score": momentum,
        "fear_greed_proxy": fg_label,
        "fear_greed_value": fg_value,
        "correlation_to_crypto_market": crypto_corr,
        "current_price": current_price,
        "signal": signal,
    }
