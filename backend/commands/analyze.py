"""
ANALYZE command — Full 16-layer AI analysis.

Triggered when user enters a bare ticker (e.g., "AAPL <GO>")
or explicitly types "AAPL ANALYZE <GO>".
"""
from __future__ import annotations

import asyncio
import json

from commands.registry import register, ParsedCommand
from agent.orchestrator import AnalysisAgent

_agent = AnalysisAgent()


@register("ANALYZE", view="FullAnalysis")
async def analyze(cmd: ParsedCommand):
    """Run full 16-layer analysis with dual AI synthesis."""
    if not cmd.ticker:
        raise ValueError("ANALYZE requires a ticker. Example: AAPL ANALYZE <GO>")

    ticker = cmd.ticker

    # Collect ALL available data from every command handler
    collected_data = await _collect_data(ticker)

    # Run full analysis
    result = await _agent.full_analysis(
        ticker=ticker,
        collected_data=collected_data,
        tier=getattr(cmd, 'tier', 'STANDARD'),
    )

    return result


async def _collect_data(ticker: str) -> dict:
    """Collect comprehensive data from ALL command handlers for the analysis.

    Gathers: price data, company profile, financials, analyst ratings,
    earnings estimates, insider trades, peer comparison, and patterns.
    This data is fed to ALL 3 AI analysts for deep analysis.
    """
    from commands.registry import COMMANDS, ParsedCommand

    collected = {}

    # Define all data sources to collect
    sources = {
        "GP": {"key": "gp_raw", "extract": lambda d: {"ohlcv": d.get("ohlcv", [])}},
        "DES": {"key": "des_raw", "extract": lambda d: {
            "profile": d.get("profile", {}),
            "metrics": d.get("metrics", {}),
        }},
        "FA": {"key": "fa_raw", "extract": lambda d: {
            "income_statement": d.get("income_statement", []),
            "balance_sheet": d.get("balance_sheet", []),
            "cash_flow": d.get("cash_flow", []),
            "ratios": d.get("ratios", []),
        }},
        "ANR": {"key": "anr_raw", "extract": lambda d: {
            "recommendations": d.get("recommendations", []),
            "consensus": d.get("consensus", []),
        }},
        "EE": {"key": "ee_raw", "extract": lambda d: {
            "consensus": d.get("consensus", []),
            "historical": d.get("historical", []),
        }},
        "RV": {"key": "rv_raw", "extract": lambda d: {
            "peers": d.get("peers", []),
            "target": d.get("target", ""),
            "profile": d.get("profile", {}),
        }},
        "INSIDER": {"key": "insider_raw", "extract": lambda d: d},
    }

    async def _fetch_source(cmd_name: str, info: dict):
        if cmd_name not in COMMANDS:
            return info["key"], None
        handler, _ = COMMANDS[cmd_name]
        try:
            data = await handler(ParsedCommand(raw="", command=cmd_name, ticker=ticker))
            return info["key"], info["extract"](data)
        except Exception:
            return info["key"], None

    # Run ALL data fetches in parallel
    tasks = [_fetch_source(cmd_name, info) for cmd_name, info in sources.items()]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    for result in results:
        if isinstance(result, Exception):
            continue
        key, data = result
        if data:
            collected.update(data)

    # Also try options data
    if "OVDV" in COMMANDS:
        try:
            handler, _ = COMMANDS["OVDV"]
            ovdv_data = await handler(ParsedCommand(raw="", command="OVDV", ticker=ticker))
            if "surface" in ovdv_data:
                collected["options"] = [
                    {"strike": p["strike"], "expiry": 30 / 365, "iv": p["implied_volatility"]}
                    for p in ovdv_data["surface"][:20]
                ]
        except Exception:
            pass

    # Build text summaries for AI analysts from collected data
    collected["financial_summary"] = _build_financial_summary(collected)
    collected["analyst_summary"] = _build_analyst_summary(collected)
    collected["insider_summary"] = _build_insider_summary(collected)
    collected["pattern_summary"] = "See pattern recognition data."
    collected["peer_summary"] = _build_peer_summary(collected)
    collected["earnings_summary"] = _build_earnings_summary(collected)

    return collected


def _build_financial_summary(data: dict) -> str:
    """Build text summary of financials for AI analysts."""
    income = data.get("income_statement", [])
    balance = data.get("balance_sheet", [])
    cashflow = data.get("cash_flow", [])
    ratios = data.get("ratios", [])
    metrics = data.get("metrics", {})

    lines = []

    # Key metrics
    if metrics:
        m = metrics
        lines.append(f"KEY METRICS: P/E={m.get('pe_ratio', 'N/A')}, "
                     f"EPS=${m.get('eps', 'N/A')}, Beta={m.get('beta', 'N/A')}, "
                     f"P/B={m.get('pb_ratio', 'N/A')}, P/S={m.get('ps_ratio', 'N/A')}, "
                     f"ROE={m.get('roe_ttm', 'N/A')}%, ROA={m.get('roa_ttm', 'N/A')}%, "
                     f"Gross Margin={m.get('gross_margin', 'N/A')}%, "
                     f"Net Margin={m.get('net_margin', 'N/A')}%, "
                     f"D/E={m.get('debt_to_equity', 'N/A')}, "
                     f"52W High={m.get('52w_high', 'N/A')}, 52W Low={m.get('52w_low', 'N/A')}")

    # Income statement trends
    if income:
        lines.append("INCOME STATEMENT (recent periods):")
        for row in income[:3]:
            lines.append(f"  {row.get('period','?')}: Rev=${_fmt_num(row.get('revenue',0))}, "
                        f"Net Income=${_fmt_num(row.get('net_income',0))}, "
                        f"EPS=${row.get('eps', 0):.2f}, "
                        f"EBITDA=${_fmt_num(row.get('ebitda',0))}")

    # Balance sheet
    if balance:
        lines.append("BALANCE SHEET (latest):")
        b = balance[0]
        lines.append(f"  Assets=${_fmt_num(b.get('total_assets',0))}, "
                    f"Debt=${_fmt_num(b.get('total_debt',0))}, "
                    f"Cash=${_fmt_num(b.get('cash_and_equivalents',0))}, "
                    f"Equity=${_fmt_num(b.get('total_equity',0))}")

    # Cash flow
    if cashflow:
        lines.append("CASH FLOW (latest):")
        c = cashflow[0]
        lines.append(f"  OCF=${_fmt_num(c.get('operating_cash_flow',0))}, "
                    f"CapEx=${_fmt_num(c.get('capital_expenditure',0))}, "
                    f"FCF=${_fmt_num(c.get('free_cash_flow',0))}")

    # Ratios
    if ratios:
        lines.append("RATIOS:")
        r = ratios[0]
        lines.append(f"  P/E={r.get('pe_ratio',0):.1f}, ROE={r.get('return_on_equity',0):.2f}, "
                    f"D/E={r.get('debt_to_equity',0):.2f}")

    return "\n".join(lines) if lines else "No financial data available."


def _build_analyst_summary(data: dict) -> str:
    """Build text summary of analyst ratings."""
    recs = data.get("recommendations", [])
    if not recs:
        return "No analyst ratings available."

    lines = ["WALL STREET ANALYST RATINGS:"]
    buy = hold = sell = 0
    for r in recs:
        rating = r.get("rating", "").upper()
        lines.append(f"  {r.get('firm','?')}: {rating} (target: ${r.get('price_target',0)}) [{r.get('date','')}]")
        if "BUY" in rating or "OUTPERFORM" in rating or "OVERWEIGHT" in rating:
            buy += 1
        elif "SELL" in rating or "UNDERPERFORM" in rating or "UNDERWEIGHT" in rating:
            sell += 1
        else:
            hold += 1

    lines.append(f"  CONSENSUS: {buy} Buy / {hold} Hold / {sell} Sell")
    return "\n".join(lines)


def _build_insider_summary(data: dict) -> str:
    """Build text summary of insider trading."""
    insider = data.get("insider_raw")
    if not insider or isinstance(insider, Exception):
        return "No insider trading data available."

    if isinstance(insider, dict):
        trades = insider.get("trades", [])
        summary = insider.get("summary", {})
        if summary:
            return (f"INSIDER TRADING: Net buys={summary.get('net_buys',0)}, "
                   f"Net sells={summary.get('net_sells',0)}, "
                   f"Net value=${_fmt_num(summary.get('net_value',0))}, "
                   f"Signal={summary.get('signal','N/A')}")
    return "No insider trading data available."


def _build_peer_summary(data: dict) -> str:
    """Build text summary of peer comparison."""
    peers = data.get("peers", [])
    if not peers:
        return "No peer comparison data available."

    lines = ["PEER COMPARISON:"]
    for p in peers[:5]:
        lines.append(f"  {p.get('symbol','?')}: P/E={p.get('pe_ratio',0):.1f}, "
                    f"P/B={p.get('price_to_book',0):.1f}, "
                    f"ROE={p.get('return_on_equity',0):.1%}, "
                    f"MktCap=${_fmt_num(p.get('market_cap',0))}")
    return "\n".join(lines)


def _build_earnings_summary(data: dict) -> str:
    """Build text summary of earnings estimates."""
    consensus = data.get("consensus", [])
    historical = data.get("historical", [])

    lines = []
    if consensus:
        lines.append("EARNINGS ESTIMATES:")
        for e in consensus[:4]:
            lines.append(f"  {e.get('period','?')}: Est EPS=${e.get('estimated_eps',0):.2f} "
                        f"(Low=${e.get('eps_low',0):.2f}, High=${e.get('eps_high',0):.2f}, "
                        f"Analysts={e.get('number_of_analysts',0)})")

    if historical:
        lines.append("EARNINGS HISTORY:")
        for h in historical[:4]:
            actual = h.get('eps_actual', 0)
            est = h.get('eps_estimated', 0)
            surprise = "BEAT" if actual > est else "MISS" if actual < est else "MET"
            lines.append(f"  {h.get('date','?')}: Actual=${actual:.2f} vs Est=${est:.2f} → {surprise}")

    return "\n".join(lines) if lines else "No earnings data available."


def _fmt_num(val) -> str:
    """Format number to human readable (B/M/K)."""
    try:
        v = float(val)
    except (TypeError, ValueError):
        return "N/A"
    if abs(v) >= 1e12:
        return f"{v/1e12:.1f}T"
    if abs(v) >= 1e9:
        return f"{v/1e9:.1f}B"
    if abs(v) >= 1e6:
        return f"{v/1e6:.1f}M"
    if abs(v) >= 1e3:
        return f"{v/1e3:.1f}K"
    return f"{v:.2f}"
