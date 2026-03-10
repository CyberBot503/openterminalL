"""
Pattern Database — Track historical success rates for self-learning.

Records each detected pattern with its eventual outcome,
then recalculates success rates for confidence scoring.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


async def record_detection(
    session: AsyncSession,
    ticker: str,
    pattern_name: str,
    pattern_type: str,
    detection_price: float,
    target_price: float,
    stop_loss: float,
    confidence: float,
) -> int | None:
    """Record a new pattern detection."""
    from db.models import PatternDetection

    detection = PatternDetection(
        ticker=ticker,
        pattern_name=pattern_name,
        pattern_type=pattern_type,
        detection_date=datetime.now(timezone.utc),
        detection_price=detection_price,
        target_price=target_price,
        stop_loss=stop_loss,
        confidence=confidence,
    )
    session.add(detection)
    await session.commit()
    await session.refresh(detection)
    return detection.id


async def update_outcome(
    session: AsyncSession,
    detection_id: int,
    outcome: str,
    outcome_price: float,
) -> None:
    """Update a detection with its outcome (hit_target / hit_stop / expired)."""
    from db.models import PatternDetection

    stmt = select(PatternDetection).where(PatternDetection.id == detection_id)
    result = await session.execute(stmt)
    detection = result.scalar_one_or_none()
    if detection:
        detection.outcome = outcome
        detection.outcome_price = outcome_price
        detection.outcome_date = datetime.now(timezone.utc)
        await session.commit()


async def get_success_rates(
    session: AsyncSession,
    min_samples: int = 10,
) -> dict[str, dict]:
    """Get historical success rates for each pattern type."""
    from db.models import PatternDetection

    stmt = (
        select(
            PatternDetection.pattern_name,
            func.count().label("total"),
            func.sum(
                func.cast(PatternDetection.outcome == "hit_target", int)
            ).label("successes"),
        )
        .where(PatternDetection.outcome.isnot(None))
        .group_by(PatternDetection.pattern_name)
    )

    result = await session.execute(stmt)
    rates = {}

    for row in result:
        name = row.pattern_name
        total = row.total
        successes = row.successes or 0

        if total >= min_samples:
            rates[name] = {
                "success_rate": round(successes / total * 100, 1),
                "total_detections": total,
                "successful": successes,
            }

    return rates
