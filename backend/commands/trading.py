"""Trading system — Paper trades, real trade tracking, and algo bot."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import select, func, desc

from config import TRADING_STARTING_BALANCE

router = APIRouter()


# ── Request / Response Models ──

class PlaceTradeRequest(BaseModel):
    trade_type: str
    ticker: str
    side: str
    quantity: float
    entry_price: float
    stop_loss: float = 0.0
    take_profit: float = 0.0
    composite_score: float = 0.0
    analysis_snapshot: str = ""
    notes: str = ""


class CloseTradeRequest(BaseModel):
    trade_id: int
    exit_price: float


class AlgoConfigRequest(BaseModel):
    min_composite_score: Optional[float] = None
    min_blended_probability: Optional[float] = None
    require_buy_verdict: Optional[int] = None
    max_open_positions: Optional[int] = None
    default_quantity: Optional[float] = None
    default_stop_loss_pct: Optional[float] = None
    default_take_profit_pct: Optional[float] = None


# ── Helpers ──

async def _get_available_cash(session, trade_type: str) -> float:
    """Compute available cash for a given trade type from Trade records."""
    from db.models import Trade
    result = await session.execute(
        select(Trade).where(Trade.trade_type == trade_type)
    )
    trades = result.scalars().all()
    invested = sum(t.entry_price * t.quantity for t in trades if t.status == "open")
    realized_pnl = sum(t.pnl for t in trades if t.status == "closed")
    return TRADING_STARTING_BALANCE + realized_pnl - invested


# ── Endpoints ──

@router.post("/place")
async def place_trade(req: PlaceTradeRequest):
    try:
        from db.database import get_session
        from db.models import Trade
    except ImportError:
        raise HTTPException(500, "Database not available")

    if req.trade_type not in ("paper", "real", "algo"):
        raise HTTPException(400, "trade_type must be paper, real, or algo")
    if req.side not in ("BUY", "SELL"):
        raise HTTPException(400, "side must be BUY or SELL")

    async with get_session() as session:
        trade_cost = req.entry_price * req.quantity
        available = await _get_available_cash(session, req.trade_type)
        if trade_cost > available:
            raise HTTPException(
                400,
                f"Insufficient funds. Required: ${trade_cost:,.2f}, Available: ${available:,.2f}",
            )

        trade = Trade(
            trade_type=req.trade_type,
            ticker=req.ticker.upper(),
            side=req.side,
            quantity=req.quantity,
            entry_price=req.entry_price,
            stop_loss=req.stop_loss,
            take_profit=req.take_profit,
            composite_score=req.composite_score,
            analysis_snapshot=req.analysis_snapshot,
            notes=req.notes,
            status="open",
        )
        session.add(trade)
        await session.flush()
        return {
            "id": trade.id, "ticker": trade.ticker,
            "trade_type": trade.trade_type, "side": trade.side,
            "quantity": trade.quantity, "entry_price": trade.entry_price,
            "status": "open",
        }


@router.post("/close")
async def close_trade(req: CloseTradeRequest):
    try:
        from db.database import get_session
        from db.models import Trade
    except ImportError:
        raise HTTPException(500, "Database not available")

    async with get_session() as session:
        result = await session.execute(
            select(Trade).where(Trade.id == req.trade_id)
        )
        trade = result.scalar_one_or_none()
        if not trade:
            raise HTTPException(404, "Trade not found")
        if trade.status != "open":
            raise HTTPException(400, "Trade already closed")

        trade.exit_price = req.exit_price
        trade.status = "closed"
        trade.closed_at = datetime.utcnow().isoformat()

        if trade.side == "BUY":
            trade.pnl = round((req.exit_price - trade.entry_price) * trade.quantity, 2)
            trade.pnl_pct = round(
                ((req.exit_price - trade.entry_price) / trade.entry_price) * 100, 2
            ) if trade.entry_price else 0
        else:
            trade.pnl = round((trade.entry_price - req.exit_price) * trade.quantity, 2)
            trade.pnl_pct = round(
                ((trade.entry_price - req.exit_price) / trade.entry_price) * 100, 2
            ) if trade.entry_price else 0

        return {
            "id": trade.id, "ticker": trade.ticker, "pnl": trade.pnl,
            "pnl_pct": trade.pnl_pct, "status": "closed",
        }


@router.get("/list")
async def list_trades(trade_type: str = "", status: str = ""):
    try:
        from db.database import get_session
        from db.models import Trade
    except ImportError:
        return []

    async with get_session() as session:
        q = select(Trade).order_by(desc(Trade.id))
        if trade_type:
            q = q.where(Trade.trade_type == trade_type)
        if status:
            q = q.where(Trade.status == status)
        q = q.limit(200)
        result = await session.execute(q)
        trades = result.scalars().all()
        return [
            {
                "id": t.id, "trade_type": t.trade_type, "ticker": t.ticker,
                "side": t.side, "quantity": t.quantity,
                "entry_price": t.entry_price, "exit_price": t.exit_price,
                "status": t.status, "stop_loss": t.stop_loss,
                "take_profit": t.take_profit,
                "pnl": t.pnl, "pnl_pct": t.pnl_pct,
                "composite_score": t.composite_score,
                "notes": t.notes,
                "opened_at": t.opened_at.isoformat() if t.opened_at else "",
                "closed_at": t.closed_at or "",
            }
            for t in trades
        ]


@router.get("/summary")
async def trade_summary(trade_type: str = ""):
    try:
        from db.database import get_session
        from db.models import Trade
    except ImportError:
        return {"total_trades": 0, "open_trades": 0, "closed_trades": 0,
                "total_pnl": 0, "win_rate": 0, "avg_pnl_pct": 0,
                "best_trade_pnl": 0, "worst_trade_pnl": 0}

    async with get_session() as session:
        q = select(Trade)
        if trade_type:
            q = q.where(Trade.trade_type == trade_type)
        result = await session.execute(q)
        trades = result.scalars().all()

        total = len(trades)
        open_t = [t for t in trades if t.status == "open"]
        closed_t = [t for t in trades if t.status == "closed"]
        wins = [t for t in closed_t if t.pnl > 0]

        return {
            "total_trades": total,
            "open_trades": len(open_t),
            "closed_trades": len(closed_t),
            "total_pnl": round(sum(t.pnl for t in closed_t), 2),
            "win_rate": round(len(wins) / len(closed_t) * 100, 1) if closed_t else 0,
            "avg_pnl_pct": round(
                sum(t.pnl_pct for t in closed_t) / len(closed_t), 2
            ) if closed_t else 0,
            "best_trade_pnl": max((t.pnl for t in closed_t), default=0),
            "worst_trade_pnl": min((t.pnl for t in closed_t), default=0),
        }


@router.get("/balance")
async def account_balance(trade_type: str = ""):
    try:
        from db.database import get_session
        from db.models import Trade
    except ImportError:
        return {
            "starting_balance": TRADING_STARTING_BALANCE,
            "available_cash": TRADING_STARTING_BALANCE,
            "invested": 0, "realized_pnl": 0,
            "account_value": TRADING_STARTING_BALANCE,
        }

    async with get_session() as session:
        q = select(Trade)
        if trade_type:
            q = q.where(Trade.trade_type == trade_type)
        result = await session.execute(q)
        trades = result.scalars().all()

        invested = sum(t.entry_price * t.quantity for t in trades if t.status == "open")
        realized_pnl = sum(t.pnl for t in trades if t.status == "closed")
        available_cash = TRADING_STARTING_BALANCE + realized_pnl - invested
        account_value = TRADING_STARTING_BALANCE + realized_pnl

        return {
            "starting_balance": TRADING_STARTING_BALANCE,
            "available_cash": round(available_cash, 2),
            "invested": round(invested, 2),
            "realized_pnl": round(realized_pnl, 2),
            "account_value": round(account_value, 2),
        }


# ── Algo Bot Endpoints ──

@router.get("/algo/status")
async def algo_status():
    try:
        from db.database import get_session
        from db.models import AlgoBotConfig
    except ImportError:
        return {"enabled": False, "config": {}}

    async with get_session() as session:
        result = await session.execute(select(AlgoBotConfig).limit(1))
        config = result.scalar_one_or_none()
        if not config:
            return {"enabled": False, "config": {}}
        return {
            "enabled": bool(config.enabled),
            "config": {
                "min_composite_score": config.min_composite_score,
                "min_blended_probability": config.min_blended_probability,
                "require_buy_verdict": config.require_buy_verdict,
                "max_open_positions": config.max_open_positions,
                "default_quantity": config.default_quantity,
                "default_stop_loss_pct": config.default_stop_loss_pct,
                "default_take_profit_pct": config.default_take_profit_pct,
            },
        }


@router.post("/algo/toggle")
async def algo_toggle():
    try:
        from db.database import get_session
        from db.models import AlgoBotConfig
    except ImportError:
        raise HTTPException(500, "Database not available")

    async with get_session() as session:
        result = await session.execute(select(AlgoBotConfig).limit(1))
        config = result.scalar_one_or_none()
        if not config:
            config = AlgoBotConfig()
            session.add(config)
            await session.flush()
        config.enabled = 0 if config.enabled else 1
        return {"enabled": bool(config.enabled)}


@router.post("/algo/config")
async def algo_update_config(req: AlgoConfigRequest):
    try:
        from db.database import get_session
        from db.models import AlgoBotConfig
    except ImportError:
        raise HTTPException(500, "Database not available")

    async with get_session() as session:
        result = await session.execute(select(AlgoBotConfig).limit(1))
        config = result.scalar_one_or_none()
        if not config:
            config = AlgoBotConfig()
            session.add(config)
            await session.flush()
        if req.min_composite_score is not None:
            config.min_composite_score = req.min_composite_score
        if req.min_blended_probability is not None:
            config.min_blended_probability = req.min_blended_probability
        if req.require_buy_verdict is not None:
            config.require_buy_verdict = req.require_buy_verdict
        if req.max_open_positions is not None:
            config.max_open_positions = req.max_open_positions
        if req.default_quantity is not None:
            config.default_quantity = req.default_quantity
        if req.default_stop_loss_pct is not None:
            config.default_stop_loss_pct = req.default_stop_loss_pct
        if req.default_take_profit_pct is not None:
            config.default_take_profit_pct = req.default_take_profit_pct
        return {"status": "updated"}


@router.get("/algo/log")
async def algo_log(limit: int = 50):
    try:
        from db.database import get_session
        from db.models import AlgoBotLog
    except ImportError:
        return []

    async with get_session() as session:
        result = await session.execute(
            select(AlgoBotLog).order_by(desc(AlgoBotLog.id)).limit(limit)
        )
        logs = result.scalars().all()
        return [
            {
                "id": l.id, "ticker": l.ticker,
                "composite_score": l.composite_score,
                "blended_probability": l.blended_probability,
                "verdict": l.verdict, "decision": l.decision,
                "reason": l.reason, "trade_id": l.trade_id,
                "evaluated_at": l.evaluated_at.isoformat() if l.evaluated_at else "",
            }
            for l in logs
        ]
