"""
Algo Bot — Evaluates tickers and auto paper-trades when criteria are met.

Hooked into the ANALYZE command completion in registry.py.
"""
from __future__ import annotations

import json
import logging
from datetime import datetime

import numpy as np

from config import TRADING_STARTING_BALANCE

logger = logging.getLogger(__name__)


async def evaluate_ticker(ticker: str, analysis_data: dict) -> dict:
    """
    Evaluate a ticker after ANALYZE completes.
    If criteria met and bot enabled, auto paper-trade.
    """
    try:
        from db.database import get_session
        from db.models import Trade, AlgoBotConfig, AlgoBotLog
        from sqlalchemy import select, func
    except ImportError:
        return {"decision": "DISABLED", "reason": "DB not available"}

    async with get_session() as session:
        # 1. Get bot config
        result = await session.execute(select(AlgoBotConfig).limit(1))
        config = result.scalar_one_or_none()
        if not config or not config.enabled:
            return {"decision": "DISABLED", "reason": "Bot is disabled"}

        # 2. Extract metrics
        layers = analysis_data.get("layer_results", {})
        dashboard = layers.get("dashboard", {})
        regime = layers.get("regime_detection", {})
        ml = layers.get("ml_meta_model", {})
        scenario = layers.get("scenario_triangle", {})
        squeeze = layers.get("squeeze_sim", {})

        blended = ml.get("blended_probability", 0.5)
        verdict = dashboard.get("verdict", "HOLD")
        current_price = analysis_data.get("current_price", 0)

        # Composite score (same formula as cross_panel.py)
        composite = (
            0.25 * blended
            + 0.15 * (scenario.get("expected_return_pct", 0) / 100 + 0.5)
            + 0.15 * min(scenario.get("risk_reward_ratio", 1.0) / 5, 1.0)
            + 0.10 * (1 - squeeze.get("squeeze_instability_index", 50) / 100)
            + 0.10 * regime.get("composite_score", 2.5) / 4
            + 0.10 * dashboard.get("model_confidence", 0.5)
            + 0.15 * regime.get("hurst_exponent", 0.5)
        )
        composite_score = round(float(np.clip(composite * 100, 0, 100)), 1)

        # 3. Evaluate thresholds
        decision = "SKIP"
        reasons = []

        passes_score = composite_score >= config.min_composite_score
        passes_prob = blended >= config.min_blended_probability
        passes_verdict = (
            not config.require_buy_verdict
            or "BUY" in verdict.upper()
        )

        if not passes_score:
            reasons.append(f"Score {composite_score} < {config.min_composite_score}")
        if not passes_prob:
            reasons.append(f"Prob {blended:.2f} < {config.min_blended_probability}")
        if not passes_verdict:
            reasons.append(f"Verdict '{verdict}' not bullish")

        # 4. Check positions
        trade_id = 0
        if passes_score and passes_prob and passes_verdict:
            # Check duplicate
            dup = await session.execute(
                select(Trade).where(
                    Trade.trade_type == "algo",
                    Trade.ticker == ticker.upper(),
                    Trade.status == "open",
                )
            )
            if dup.scalar_one_or_none():
                decision = "ALREADY_OPEN"
                reasons.append(f"Already open algo position in {ticker}")
            else:
                # Check max positions
                cnt = await session.execute(
                    select(func.count(Trade.id)).where(
                        Trade.trade_type == "algo",
                        Trade.status == "open",
                    )
                )
                n_open = cnt.scalar() or 0
                if n_open >= config.max_open_positions:
                    decision = "MAX_POSITIONS"
                    reasons.append(f"At max ({n_open}/{config.max_open_positions})")
                else:
                    # Check available funds
                    all_algo = await session.execute(
                        select(Trade).where(Trade.trade_type == "algo")
                    )
                    all_algo_trades = all_algo.scalars().all()
                    algo_invested = sum(
                        t.entry_price * t.quantity
                        for t in all_algo_trades if t.status == "open"
                    )
                    algo_realized = sum(
                        t.pnl for t in all_algo_trades if t.status == "closed"
                    )
                    algo_cash = TRADING_STARTING_BALANCE + algo_realized - algo_invested
                    trade_cost = current_price * config.default_quantity

                    if trade_cost > algo_cash:
                        decision = "INSUFFICIENT_FUNDS"
                        reasons.append(
                            f"Need ${trade_cost:,.0f}, have ${algo_cash:,.0f}"
                        )
                    else:
                        decision = "TRADE"

        reason = "; ".join(reasons) if reasons else "All criteria met"

        # 5. Place trade
        if decision == "TRADE" and current_price > 0:
            sl = current_price * (1 - config.default_stop_loss_pct / 100)
            tp = current_price * (1 + config.default_take_profit_pct / 100)
            trade = Trade(
                trade_type="algo",
                ticker=ticker.upper(),
                side="BUY",
                quantity=config.default_quantity,
                entry_price=current_price,
                stop_loss=round(sl, 2),
                take_profit=round(tp, 2),
                composite_score=composite_score,
                analysis_snapshot=json.dumps({
                    "verdict": verdict,
                    "blended_probability": blended,
                    "composite_score": composite_score,
                    "regime": regime.get("composite_state", ""),
                    "confidence": dashboard.get("model_confidence", 0),
                }),
                status="open",
            )
            session.add(trade)
            await session.flush()
            trade_id = trade.id

        # 6. Log decision
        log = AlgoBotLog(
            ticker=ticker.upper(),
            composite_score=composite_score,
            blended_probability=round(blended, 4),
            verdict=verdict,
            decision=decision,
            reason=reason,
            trade_id=trade_id,
        )
        session.add(log)

    return {
        "decision": decision,
        "reason": reason,
        "trade_id": trade_id,
        "composite_score": composite_score,
    }
