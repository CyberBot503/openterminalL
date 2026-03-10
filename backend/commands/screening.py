"""
Equity Screening: EQS command.

SQL-like query interface for filtering stocks by fundamental criteria.
Example: P/E < 15 AND ROE > 20% AND Market Cap > 10B
"""

from __future__ import annotations

import re

from openbb import obb

from commands.registry import register, ParsedCommand


def _to_records(result) -> list[dict]:
    try:
        df = result.to_df().reset_index()
        for col in df.select_dtypes(include=["datetime64", "datetimetz"]).columns:
            df[col] = df[col].astype(str)
        return df.to_dict(orient="records")
    except Exception:
        return []


# Field name mapping: user-friendly names -> actual data field names
FIELD_MAP = {
    "pe": "pe_ratio",
    "p/e": "pe_ratio",
    "pe_ratio": "pe_ratio",
    "roe": "return_on_equity",
    "roa": "return_on_assets",
    "market_cap": "market_cap",
    "marketcap": "market_cap",
    "price": "price",
    "volume": "volume",
    "dividend_yield": "dividend_yield",
    "eps": "eps",
    "revenue": "revenue",
    "profit_margin": "profit_margin",
    "debt_equity": "debt_to_equity",
    "beta": "beta",
    "sector": "sector",
    "industry": "industry",
}


def parse_screen_query(query: str) -> list[dict]:
    """
    Parse a SQL-like screening query into filter conditions.

    Example: "P/E < 15 AND ROE > 20" ->
      [{"field": "pe_ratio", "op": "<", "value": 15},
       {"field": "return_on_equity", "op": ">", "value": 0.20}]
    """
    if not query:
        return []

    conditions = []
    parts = re.split(r"\s+AND\s+", query, flags=re.IGNORECASE)

    for part in parts:
        match = re.match(
            r"(\w+[/]?\w*)\s*(>=|<=|!=|>|<|=)\s*(\S+)",
            part.strip(),
        )
        if match:
            field_name = match.group(1).lower()
            op = match.group(2)
            raw_value = match.group(3)

            mapped_field = FIELD_MAP.get(field_name, field_name)

            # Parse value — handle percentages and suffixes
            try:
                if raw_value.endswith("%"):
                    value = float(raw_value[:-1]) / 100
                elif raw_value.upper().endswith("B"):
                    value = float(raw_value[:-1]) * 1_000_000_000
                elif raw_value.upper().endswith("M"):
                    value = float(raw_value[:-1]) * 1_000_000
                else:
                    value = float(raw_value)
            except ValueError:
                value = raw_value  # string comparison

            conditions.append({
                "field": mapped_field,
                "op": op,
                "value": value,
            })

    return conditions


def apply_filters(records: list[dict], conditions: list[dict]) -> list[dict]:
    """Apply parsed filter conditions to a list of records."""
    ops = {
        ">": lambda a, b: a > b,
        "<": lambda a, b: a < b,
        ">=": lambda a, b: a >= b,
        "<=": lambda a, b: a <= b,
        "=": lambda a, b: a == b,
        "!=": lambda a, b: a != b,
    }

    filtered = []
    for rec in records:
        passes = True
        for cond in conditions:
            val = rec.get(cond["field"])
            if val is None:
                passes = False
                break
            try:
                op_func = ops.get(cond["op"])
                if op_func and not op_func(float(val), float(cond["value"])):
                    passes = False
                    break
            except (ValueError, TypeError):
                passes = False
                break
        if passes:
            filtered.append(rec)

    return filtered


@register("EQS", view="EquityScreener")
async def eqs_handler(cmd: ParsedCommand) -> dict:
    """
    Equity Screener: filter stocks by fundamental criteria.

    Pass filter query as args: EQS PE < 15 AND ROE > 20
    """
    query = " ".join(cmd.args) if cmd.args else ""
    conditions = parse_screen_query(query)

    # Use OpenBB screener or fetch broad market data
    try:
        screener = obb.equity.screener(provider="fmp")
        all_stocks = _to_records(screener)
    except Exception:
        # Fallback: fetch a batch of well-known stocks
        tickers = [
            "AAPL", "MSFT", "GOOGL", "AMZN", "META", "TSLA", "NVDA",
            "JPM", "JNJ", "V", "PG", "UNH", "HD", "MA", "DIS",
            "PYPL", "NFLX", "ADBE", "CRM", "INTC", "AMD", "QCOM",
            "BA", "CAT", "GS", "MMM", "KO", "PEP", "WMT", "COST",
        ]
        all_stocks = []
        for t in tickers:
            try:
                metrics = obb.equity.fundamental.metrics(t)
                data = _to_records(metrics)
                if data:
                    data[0]["symbol"] = t
                    all_stocks.append(data[0])
            except Exception:
                continue

    # Apply user filters
    if conditions:
        results = apply_filters(all_stocks, conditions)
    else:
        results = all_stocks

    return {
        "query": query,
        "conditions": conditions,
        "results": results[:100],  # cap at 100 results
        "total_matches": len(results),
        "available_fields": list(FIELD_MAP.keys()),
    }
