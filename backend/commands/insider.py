"""
INSIDER command — SEC Form 4 insider trading data.

Shows recent insider transactions with sentiment scoring.
All data is REAL from SEC EDGAR, OpenInsider, and FMP APIs.
No demo/fake data fallback — if APIs fail, returns empty result.
"""
from __future__ import annotations

import logging

from commands.registry import register, ParsedCommand

logger = logging.getLogger(__name__)


@register("INSIDER", view="InsiderTrading")
async def insider(cmd: ParsedCommand):
    """Display insider trading activity for a ticker."""
    if not cmd.ticker:
        raise ValueError("INSIDER requires a ticker. Example: AAPL INSIDER <GO>")

    ticker = cmd.ticker

    # Try to fetch real data from multiple sources
    try:
        from data.insider_fetcher import fetch_insider_data
        result = await fetch_insider_data(ticker)
        if result and result.get("transactions"):
            # Check if any transaction has actual share/value data
            has_data = any(
                t.get("shares", 0) > 0 or t.get("value", 0) > 0
                for t in result["transactions"]
            )
            if has_data:
                return result
    except ImportError:
        logger.warning("insider_fetcher module not available")
    except Exception as e:
        logger.warning("Insider data fetch failed for %s: %s", ticker, e)

    # NO FAKE FALLBACK — return empty result with clear message
    return {
        "ticker": ticker,
        "transactions": [],
        "summary": {
            "total_buys": 0,
            "total_sells": 0,
            "total_buy_value": 0,
            "total_sell_value": 0,
            "net_value": 0,
            "sentiment_score": 50,
            "sentiment_label": "No Data",
            "cluster_buys": 0,
            "significant_transactions": 0,
        },
        "period": "Last 90 Days",
        "sources": [],
        "data_unavailable": True,
        "message": "Insider trading data is currently unavailable. SEC EDGAR and OpenInsider sources did not return data for this ticker.",
    }
