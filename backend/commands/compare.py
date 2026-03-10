"""
COMPARE command — Cross-panel ticker comparison.

Compares all tickers that have been analyzed in the current session.
Uses cached analysis results from the in-memory store.
"""
from __future__ import annotations

from commands.registry import register, ParsedCommand
from agent.cross_panel import CrossPanelComparator

_comparator = CrossPanelComparator()

# In-memory cache of analysis results per ticker
_analysis_cache: dict[str, dict] = {}


def cache_analysis(ticker: str, result: dict):
    """Store an analysis result for later comparison."""
    _analysis_cache[ticker] = result


def get_cached_tickers() -> list[str]:
    """Return list of tickers with cached analyses."""
    return list(_analysis_cache.keys())


@register("COMPARE", view="Comparison")
async def compare(cmd: ParsedCommand):
    """Compare all analyzed tickers side by side."""
    if len(_analysis_cache) < 2:
        cached = list(_analysis_cache.keys())
        return {
            "error": f"Need at least 2 analyzed tickers to compare. "
                     f"Currently have: {', '.join(cached) if cached else 'none'}. "
                     f"Analyze tickers first (e.g., AAPL <GO>, then MSFT <GO>), "
                     f"then type COMPARE <GO>.",
            "cached_tickers": cached,
        }

    result = await _comparator.compare(_analysis_cache)
    return result
