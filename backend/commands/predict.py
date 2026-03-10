"""
Prediction Markets: WSL PREDICT command.

Integrates prediction market data for event probability tracking.
"""

from __future__ import annotations

import httpx

from commands.registry import register, ParsedCommand


@register("WSL", view="PredictionMarket")
async def wsl_handler(cmd: ParsedCommand) -> dict:
    """
    WSL PREDICT: prediction market data.

    Aggregates data from public prediction market APIs
    (Polymarket, Kalshi, etc.) for real-time event probabilities.
    """
    # Check if "PREDICT" is in args
    # Command can be invoked as "WSL PREDICT <GO>" or just "WSL <GO>"

    # Fetch from Polymarket public API
    events = []

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            # Polymarket CLOB API — public markets
            resp = await client.get(
                "https://clob.polymarket.com/markets",
                params={"limit": 20, "active": True},
            )
            if resp.status_code == 200:
                markets = resp.json()
                for market in markets:
                    events.append({
                        "source": "Polymarket",
                        "title": market.get("question", ""),
                        "category": market.get("category", ""),
                        "probability": market.get("outcomePrices", []),
                        "volume": market.get("volume", 0),
                        "end_date": market.get("endDate", ""),
                        "active": market.get("active", True),
                    })
    except Exception:
        pass

    # Fallback: curated prediction data structure
    if not events:
        events = [
            {
                "source": "Demo",
                "title": "Configure prediction market API keys for live data",
                "category": "System",
                "probability": [],
                "volume": 0,
                "end_date": "",
                "active": True,
            }
        ]

    return {
        "events": events,
        "total": len(events),
    }
