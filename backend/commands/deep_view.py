"""
DEEP command — Combined all-info view for a single ticker.

Runs ANALYZE, GP, INSIDER, PATTERN, and DES in parallel,
returning all data in a single response.
"""
from __future__ import annotations

import asyncio

from commands.registry import register, ParsedCommand, COMMANDS


@register("DEEP", view="DeepView")
async def deep_view(cmd: ParsedCommand):
    if not cmd.ticker:
        raise ValueError("DEEP requires a ticker. Example: AAPL DEEP <GO>")

    ticker = cmd.ticker
    tier = getattr(cmd, 'tier', 'STANDARD')  # Get tier from command

    sub_commands = {
        "analyze": "ANALYZE",
        "chart": "GP",
        "insider": "INSIDER",
        "patterns": "PATTERN",
        "overview": "DES",
    }

    async def run_sub(key: str, command_name: str):
        if command_name not in COMMANDS:
            return key, {"error": f"{command_name} not available"}
        handler, _ = COMMANDS[command_name]
        try:
            sub_cmd = ParsedCommand(
                raw="", command=command_name, ticker=ticker, tier=tier
            )
            data = await handler(sub_cmd)
            return key, data
        except Exception as e:
            return key, {"error": str(e)}

    tasks = [run_sub(k, v) for k, v in sub_commands.items()]
    gathered = await asyncio.gather(*tasks, return_exceptions=True)

    results = {}
    for item in gathered:
        if isinstance(item, Exception):
            continue
        key, data = item
        results[key] = data

    # Extract summary from analyze data
    analyze = results.get("analyze", {})
    layers = analyze.get("layer_results", {}) if analyze else {}
    dashboard = layers.get("dashboard", {})
    ml = layers.get("ml_meta_model", {})

    return {
        "ticker": ticker,
        "tier": tier,
        "sections": results,
        "summary": {
            "verdict": dashboard.get("verdict", "N/A"),
            "blended_probability": ml.get("blended_probability", 0.5),
            "confidence": dashboard.get("model_confidence", 0.5),
            "current_price": analyze.get("current_price", 0),
        },
    }
