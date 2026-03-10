"""
Layer 7 — Agent-Based Squeeze Simulation.

Simulates market microstructure with 4 agent types:
  - Long funds (buy on value signals)
  - Short sellers (cover on loss threshold)
  - Retail momentum (buy on positive momentum)
  - Dealer gamma hedging (delta-hedge options positions)

Runs 1000 simulations x 20 steps to estimate squeeze probability.
"""
from __future__ import annotations

import numpy as np


def run_squeeze_simulation(
    short_interest_pct: float = 10.0,
    days_to_cover: float = 3.0,
    call_oi: float = 50000,
    put_oi: float = 40000,
    avg_volume: float = 5_000_000,
    borrow_cost_pct: float = 2.0,
    retail_sentiment: float = 0.5,
    current_price: float = 100.0,
    n_simulations: int = 1000,
    n_steps: int = 20,
) -> dict:
    """
    Agent-based squeeze simulation.

    Args:
        short_interest_pct: Short interest as % of float.
        days_to_cover: Short interest / avg daily volume.
        call_oi: Total call open interest.
        put_oi: Total put open interest.
        avg_volume: Average daily trading volume.
        borrow_cost_pct: Annual borrow cost for shorts (%).
        retail_sentiment: Retail bullishness [0, 1].
        current_price: Current stock price.
        n_simulations: Number of MC paths.
        n_steps: Steps per simulation.

    Returns:
        Dict with squeeze instability index, forced buy probability, etc.
    """
    rng = np.random.default_rng(seed=42)

    si_ratio = short_interest_pct / 100.0
    call_put_ratio = call_oi / max(put_oi, 1)
    gamma_exposure = (call_oi - put_oi) * 100

    squeeze_count = 0
    max_prices = []
    forced_cover_counts = []

    for _ in range(n_simulations):
        price = current_price
        short_pos = si_ratio * avg_volume * days_to_cover
        short_entry = current_price
        forced_covers = 0

        for step in range(n_steps):
            net_buying = 0.0

            # Agent 1: Short sellers — cover if loss > 15%
            short_loss = (price - short_entry) / short_entry
            if short_loss > 0.15:
                cover_pct = min(0.3, short_loss * 1.5)
                cover_shares = short_pos * cover_pct
                net_buying += cover_shares
                short_pos -= cover_shares
                forced_covers += 1

            # Borrow cost pressure — slow covering
            daily_borrow = borrow_cost_pct / 252 / 100
            if rng.random() < daily_borrow * 10:
                trickle = short_pos * 0.02
                net_buying += trickle
                short_pos -= trickle

            # Agent 2: Retail momentum — buy when price trending up
            momentum = (price - current_price) / current_price
            if momentum > 0.02:
                retail_buy = avg_volume * 0.05 * retail_sentiment * min(momentum * 10, 2.0)
                net_buying += retail_buy

            # Agent 3: Dealer gamma hedging
            if gamma_exposure > 0 and momentum > 0:
                gamma_hedge = abs(gamma_exposure) * 0.001 * momentum
                net_buying += gamma_hedge

            # Agent 4: Long funds — sell into strength for profit
            if momentum > 0.10:
                profit_taking = avg_volume * 0.03
                net_buying -= profit_taking

            # Random noise
            noise = rng.normal(0, avg_volume * 0.02)
            net_buying += noise

            # Price impact: proportional to net buying / sqrt(volume)
            impact = net_buying / np.sqrt(max(avg_volume, 1)) * 0.01
            price *= (1 + impact)
            price = max(price * 0.5, price)  # floor at 50% drop

        max_prices.append(price)
        if forced_covers > 0:
            forced_cover_counts.append(forced_covers)
        if price > current_price * 1.20:
            squeeze_count += 1

    # --- Compute squeeze metrics ---
    forced_buy_probability = len(forced_cover_counts) / n_simulations
    gamma_accelerant = min(1.0, call_put_ratio / 3.0) if call_put_ratio > 1.0 else 0.0
    borrow_risk = min(1.0, borrow_cost_pct / 20.0)

    squeeze_instability = (
        0.40 * forced_buy_probability
        + 0.30 * gamma_accelerant
        + 0.30 * borrow_risk
    ) * 100

    max_prices_arr = np.array(max_prices)

    return {
        "squeeze_instability_index": round(squeeze_instability, 1),
        "forced_buy_probability": round(forced_buy_probability, 4),
        "gamma_accelerant": round(gamma_accelerant, 4),
        "borrow_risk_score": round(borrow_risk, 4),
        "squeeze_probability_20pct": round(squeeze_count / n_simulations, 4),
        "simulation_stats": {
            "mean_terminal_price": round(float(np.mean(max_prices_arr)), 2),
            "median_terminal_price": round(float(np.median(max_prices_arr)), 2),
            "max_terminal_price": round(float(np.max(max_prices_arr)), 2),
            "pct_95_price": round(float(np.percentile(max_prices_arr, 95)), 2),
        },
        "inputs": {
            "short_interest_pct": short_interest_pct,
            "days_to_cover": days_to_cover,
            "call_put_ratio": round(call_put_ratio, 2),
            "borrow_cost_pct": borrow_cost_pct,
            "retail_sentiment": retail_sentiment,
        },
    }
