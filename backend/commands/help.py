"""
Help system: HELP command.
"""

from __future__ import annotations

from commands.registry import register, ParsedCommand, COMMANDS


COMMAND_DOCS = {
    "DES": {
        "name": "Company Description",
        "usage": "AAPL DES <GO>",
        "description": "Overview of a company: profile, financials, contacts, key metrics.",
        "requires_ticker": True,
    },
    "FA": {
        "name": "Financial Analysis",
        "usage": "AAPL FA <GO>",
        "description": "SEC filings (10-K/Q) parsed into income statement, balance sheet, cash flow. Computes ratios like EV/EBITDA.",
        "requires_ticker": True,
    },
    "RV": {
        "name": "Relative Valuation",
        "usage": "AAPL RV <GO>",
        "description": "Peer benchmarking via k-nearest neighbors on fundamental datasets.",
        "requires_ticker": True,
    },
    "EE": {
        "name": "Earnings Estimates",
        "usage": "AAPL EE <GO>",
        "description": "Consensus forecasts from analysts with revision tracking.",
        "requires_ticker": True,
    },
    "ANR": {
        "name": "Analyst Recommendations",
        "usage": "AAPL ANR <GO>",
        "description": "Analyst buy/hold/sell ratings from contributing firms. Rated on a scale of 1-5.",
        "requires_ticker": True,
    },
    "GP": {
        "name": "Price Chart",
        "usage": "AAPL GP <GO>",
        "description": "Interactive price charts with technical indicators: RSI, MACD, Bollinger Bands, SMA.",
        "requires_ticker": True,
    },
    "OVDV": {
        "name": "Volatility Surface",
        "usage": "AAPL OVDV <GO>",
        "description": "3D implied volatility surface across strike prices and maturities.",
        "requires_ticker": True,
    },
    "IMAP": {
        "name": "Intraday Market Map",
        "usage": "IMAP <GO>",
        "description": "Heat map of sector/industry performance. Real-time intraday breakdown.",
        "requires_ticker": False,
    },
    "PORT": {
        "name": "Portfolio Management",
        "usage": "PORT <GO>",
        "description": "Portfolio analytics: Monte Carlo VaR, GARCH stress testing, Sharpe/Sortino ratios, drawdowns.",
        "requires_ticker": False,
    },
    "EQS": {
        "name": "Equity Screener",
        "usage": "EQS PE < 15 AND ROE > 20 <GO>",
        "description": "SQL-like stock screener. Filter by P/E, ROE, market cap, sector, and more.",
        "requires_ticker": False,
    },
    "BTST": {
        "name": "Backtesting",
        "usage": "SPY BTST <GO>",
        "description": "Strategy simulation with genetic algorithm optimization. Default: SMA crossover.",
        "requires_ticker": False,
    },
    "WACC": {
        "name": "Weighted Avg Cost of Capital",
        "usage": "AAPL WACC <GO>",
        "description": "WACC calculation: cost of equity (CAPM), cost of debt, capital structure weights.",
        "requires_ticker": True,
    },
    "SPLC": {
        "name": "Supply Chain Analysis",
        "usage": "AAPL SPLC <GO>",
        "description": "Supplier/customer/competitor relationships, geographic revenue exposure.",
        "requires_ticker": True,
    },
    "CRPR": {
        "name": "Credit Ratings",
        "usage": "AAPL CRPR <GO>",
        "description": "Credit risk metrics: debt ratios, interest coverage, balance sheet health.",
        "requires_ticker": True,
    },
    "GMM": {
        "name": "Global Market Monitor",
        "usage": "GMM <GO>",
        "description": "Real-time cross-asset overview: equities, FX, commodities, bonds, crypto.",
        "requires_ticker": False,
    },
    "SOVM": {
        "name": "Sovereign Debt Monitor",
        "usage": "SOVM <GO>",
        "description": "Government bond yields, yield curves, CPI/GDP data by country.",
        "requires_ticker": False,
    },
    "WSL": {
        "name": "WSL PREDICT",
        "usage": "WSL PREDICT <GO>",
        "description": "Prediction market data: event probabilities from Polymarket and other sources.",
        "requires_ticker": False,
    },
    "DINE": {
        "name": "Restaurant Reviews",
        "usage": "DINE <GO>",
        "description": "User-submitted restaurant reviews. Filter by city, cuisine, price range.",
        "requires_ticker": False,
    },
    "POSH": {
        "name": "Classifieds Marketplace",
        "usage": "POSH <GO>",
        "description": "Buy/sell luxury items, real estate, vehicles, electronics, and more.",
        "requires_ticker": False,
    },
}

# Keyboard reference
KEYBOARD_REF = {
    "yellow_keys": {
        "GOVT": "Government bonds",
        "CORP": "Corporate bonds",
        "EQUITY": "Equities/stocks",
        "CMDTY": "Commodities",
        "INDEX": "Market indices",
        "CURNCY": "Currencies",
        "MTGE": "Mortgages",
        "MUNI": "Municipal bonds",
        "PFD": "Preferred stocks",
        "M-MKT": "Money markets",
    },
    "green_keys": {
        "GO": "Execute command",
        "MENU": "Back to previous menu",
        "HELP": "Access help (press twice for chat)",
        "PAGE FWD/BKWD": "Navigate pages",
        "PANEL": "Switch workspace panels (1-4)",
    },
    "red_keys": {
        "CANCEL": "Stop command / back out",
        "CONN/DEFAULT": "Login / logout",
    },
}


@register("HELP", view="Help")
async def help_handler(cmd: ParsedCommand) -> dict:
    """Display help information. Optionally specify a command for details."""
    specific = cmd.args[0].upper() if cmd.args else None

    if specific and specific in COMMAND_DOCS:
        return {
            "mode": "detail",
            "command": COMMAND_DOCS[specific],
        }

    return {
        "mode": "overview",
        "commands": COMMAND_DOCS,
        "keyboard": KEYBOARD_REF,
        "quick_start": [
            "Type a ticker + command + <GO> to get started.",
            "Example: AAPL DES <GO> — Company overview",
            "Example: MSFT GP <GO> — Price chart with indicators",
            "Example: GMM <GO> — Global market monitor",
            "Example: EQS PE < 15 <GO> — Screen stocks",
            "Press HELP <command> <GO> for details on any command.",
        ],
    }
