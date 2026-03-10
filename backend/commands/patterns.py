"""
PATTERN command — Chart pattern recognition.

Detects 20+ chart patterns using pivot-based geometric analysis
and displays them with confidence scores.

All data is REAL from actual price data analysis.
No demo/fake data fallback — if detection fails, returns empty result.
"""
from __future__ import annotations

import logging

from commands.registry import register, ParsedCommand

logger = logging.getLogger(__name__)


@register("PATTERN", view="PatternRecognition")
async def patterns(cmd: ParsedCommand):
    """Detect chart patterns for a ticker."""
    if not cmd.ticker:
        raise ValueError("PATTERN requires a ticker. Example: AAPL PATTERN <GO>")

    ticker = cmd.ticker

    # Try real pattern detection
    try:
        from data.pattern_recognition import detect_patterns
        from commands.registry import COMMANDS, ParsedCommand as PC

        # Get price data
        if "GP" in COMMANDS:
            handler, _ = COMMANDS["GP"]
            gp_data = await handler(PC(raw="", command="GP", ticker=ticker))
            ohlcv = gp_data.get("ohlcv", [])
            if ohlcv:
                result = detect_patterns(ticker, ohlcv)
                if result and result.get("patterns_detected"):
                    return result
                else:
                    logger.info("No patterns detected for %s with %d price bars", ticker, len(ohlcv))
            else:
                logger.warning("No OHLCV data available for pattern detection on %s", ticker)
        else:
            logger.warning("GP command not available for pattern detection")
    except ImportError as e:
        logger.warning("Pattern recognition module not available: %s", e)
    except Exception as e:
        logger.warning("Pattern detection failed for %s: %s", ticker, e)

    # NO FAKE FALLBACK — return empty result with clear message
    return {
        "ticker": ticker,
        "patterns_detected": [],
        "n_patterns": 0,
        "technical_score": 50,
        "trend": "neutral",
        "support_levels": [],
        "resistance_levels": [],
        "current_price": 0,
        "analysis_period": "6 months",
        "data_unavailable": True,
        "message": "No chart patterns detected. This could mean no significant patterns exist in the current price data, or price data was unavailable.",
    }
