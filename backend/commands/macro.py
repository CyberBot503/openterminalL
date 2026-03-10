"""
Macro & Fixed Income commands: GMM, SOVM.

Global Market Monitor and Sovereign Debt Monitor.
"""

from __future__ import annotations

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


# ---------------------------------------------------------------------------
# GMM — Global Market Monitor
# ---------------------------------------------------------------------------

@register("GMM", view="GlobalMarket")
async def gmm_handler(cmd: ParsedCommand) -> dict:
    """
    Global Market Monitor: real-time cross-asset price movements.
    Tracks equities, FX, commodities, bonds, crypto.
    """
    monitors = {
        "equities": {
            "S&P 500": "^GSPC",
            "DJIA": "^DJI",
            "NASDAQ": "^IXIC",
            "Russell 2000": "^RUT",
            "FTSE 100": "^FTSE",
            "DAX": "^GDAXI",
            "Nikkei 225": "^N225",
            "Hang Seng": "^HSI",
        },
        "currencies": {
            "EUR/USD": "EURUSD=X",
            "GBP/USD": "GBPUSD=X",
            "USD/JPY": "USDJPY=X",
            "USD/CHF": "USDCHF=X",
            "AUD/USD": "AUDUSD=X",
            "USD/CAD": "USDCAD=X",
        },
        "commodities": {
            "Gold": "GC=F",
            "Silver": "SI=F",
            "Crude Oil": "CL=F",
            "Natural Gas": "NG=F",
            "Copper": "HG=F",
        },
        "bonds": {
            "US 10Y": "^TNX",
            "US 2Y": "^IRX",
            "US 30Y": "^TYX",
        },
        "crypto": {
            "Bitcoin": "BTC-USD",
            "Ethereum": "ETH-USD",
        },
    }

    results = {}
    for category, assets in monitors.items():
        category_data = []
        for name, symbol in assets.items():
            try:
                quote = obb.equity.price.quote(symbol)
                q = _to_records(quote)
                if q:
                    category_data.append({
                        "name": name,
                        "symbol": symbol,
                        "price": q[0].get("last_price") or q[0].get("close") or q[0].get("price"),
                        "change": q[0].get("change"),
                        "change_percent": q[0].get("change_percent"),
                        "volume": q[0].get("volume"),
                    })
                else:
                    category_data.append({"name": name, "symbol": symbol, "price": None})
            except Exception:
                category_data.append({"name": name, "symbol": symbol, "price": None})
        results[category] = category_data

    return results


# ---------------------------------------------------------------------------
# SOVM — Sovereign Debt Monitor
# ---------------------------------------------------------------------------

@register("SOVM", view="SovereignDebt")
async def sovm_handler(cmd: ParsedCommand) -> dict:
    """
    Sovereign Debt Monitor: government bond yields, yield curves,
    CDS spreads, credit ratings by country.
    """
    # Treasury yield curve
    try:
        treasury = obb.fixedincome.rate.treasury(provider="federal_reserve")
        treasury_data = _to_records(treasury)
    except Exception:
        treasury_data = []

    # Spread / yield data for multiple maturities
    yield_curve = {}
    maturities = ["3m", "6m", "1y", "2y", "5y", "10y", "30y"]
    for mat in maturities:
        try:
            rate = obb.fixedincome.rate.treasury(maturity=mat)
            data = _to_records(rate)
            if data:
                yield_curve[mat] = data[-1].get("value") or data[-1].get("rate")
        except Exception:
            yield_curve[mat] = None

    # Economic indicators for context
    try:
        cpi = obb.economy.cpi(country="united_states")
        cpi_data = _to_records(cpi)
    except Exception:
        cpi_data = []

    try:
        gdp = obb.economy.gdp.nominal(country="united_states")
        gdp_data = _to_records(gdp)
    except Exception:
        gdp_data = []

    return {
        "yield_curve": yield_curve,
        "treasury_history": treasury_data[-30:],  # last 30 data points
        "cpi": cpi_data[-12:],  # last 12 months
        "gdp": gdp_data[-8:],  # last 8 quarters
        "maturities": maturities,
    }
