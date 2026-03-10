"""
Charting command handlers: GP, OVDV, IMAP.
"""

from __future__ import annotations

from openbb import obb

from commands.registry import register, ParsedCommand


def _to_records(result) -> list[dict]:
    try:
        df = result.to_df().reset_index()
        # Convert timestamps to strings for JSON serialization
        for col in df.select_dtypes(include=["datetime64", "datetimetz"]).columns:
            df[col] = df[col].astype(str)
        return df.to_dict(orient="records")
    except Exception:
        return []


# ---------------------------------------------------------------------------
# GP — Price Chart (candlestick + technical indicators)
# ---------------------------------------------------------------------------

@register("GP", view="PriceChart")
async def gp_handler(cmd: ParsedCommand) -> dict:
    """
    Price chart with OHLCV data and optional technical indicators.
    Supports RSI, MACD, Bollinger Bands, SMA, EMA.
    """
    ticker = cmd.ticker
    if not ticker:
        raise ValueError("GP requires a ticker. Example: AAPL GP <GO>")

    # Fetch price history
    price_data = obb.equity.price.historical(ticker, period="1y")
    records = _to_records(price_data)

    # Compute technical indicators
    indicators = {}

    try:
        df = price_data.to_df()

        # RSI(14)
        rsi = obb.technical.rsi(data=price_data.results, length=14)
        indicators["rsi"] = _to_records(rsi)
    except Exception:
        pass

    try:
        # MACD
        macd = obb.technical.macd(data=price_data.results, fast=12, slow=26, signal=9)
        indicators["macd"] = _to_records(macd)
    except Exception:
        pass

    try:
        # Bollinger Bands
        bbands = obb.technical.bbands(data=price_data.results, length=20, std=2.0)
        indicators["bbands"] = _to_records(bbands)
    except Exception:
        pass

    try:
        # SMA 50 & 200
        sma50 = obb.technical.sma(data=price_data.results, length=50)
        sma200 = obb.technical.sma(data=price_data.results, length=200)
        indicators["sma50"] = _to_records(sma50)
        indicators["sma200"] = _to_records(sma200)
    except Exception:
        pass

    return {
        "ticker": ticker,
        "ohlcv": records,
        "indicators": indicators,
    }


# ---------------------------------------------------------------------------
# OVDV — Volatility Surface (3D implied vol)
# ---------------------------------------------------------------------------

@register("OVDV", view="VolSurface")
async def ovdv_handler(cmd: ParsedCommand) -> dict:
    """
    Volatility Surface: 3D visualization of implied volatility
    across strike prices and expiration dates.
    """
    ticker = cmd.ticker
    if not ticker:
        raise ValueError("OVDV requires a ticker. Example: AAPL OVDV <GO>")

    # Fetch options chains
    try:
        chains = obb.derivatives.options.chains(ticker)
        chain_data = _to_records(chains)
    except Exception:
        chain_data = []

    # Extract surface data: strike, expiration, implied_vol
    surface_points = []
    for row in chain_data:
        iv = row.get("implied_volatility") or row.get("iv")
        strike = row.get("strike")
        expiry = row.get("expiration")
        if iv and strike and expiry:
            surface_points.append({
                "strike": strike,
                "expiration": str(expiry),
                "implied_volatility": iv,
                "option_type": row.get("option_type", "call"),
            })

    return {
        "ticker": ticker,
        "surface": surface_points,
        "raw_chains": chain_data[:500],  # limit size
    }


# ---------------------------------------------------------------------------
# IMAP — Intraday Market Map (sector heat map)
# ---------------------------------------------------------------------------

@register("IMAP", view="HeatMap")
async def imap_handler(cmd: ParsedCommand) -> dict:
    """
    Intraday Market Map: heat map of sector/industry performance.
    Shows real-time performance breakdown.
    """
    # Fetch major index constituents or sector ETFs
    sectors = {
        "Technology": "XLK",
        "Healthcare": "XLV",
        "Financials": "XLF",
        "Consumer Discretionary": "XLY",
        "Consumer Staples": "XLP",
        "Energy": "XLE",
        "Industrials": "XLI",
        "Materials": "XLB",
        "Utilities": "XLU",
        "Real Estate": "XLRE",
        "Communication": "XLC",
    }

    sector_data = []
    for name, etf in sectors.items():
        try:
            quote = obb.equity.price.quote(etf)
            q = _to_records(quote)
            if q:
                sector_data.append({
                    "sector": name,
                    "etf": etf,
                    "price": q[0].get("last_price") or q[0].get("close"),
                    "change_percent": q[0].get("change_percent", 0),
                    "volume": q[0].get("volume", 0),
                })
        except Exception:
            sector_data.append({"sector": name, "etf": etf, "change_percent": 0})

    return {
        "sectors": sector_data,
    }
