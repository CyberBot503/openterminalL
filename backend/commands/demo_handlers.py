"""
Demo command handlers — used when OpenBB is not installed.
Provides realistic sample data so the UI can be previewed locally.
On Replit with Python 3.11+ and OpenBB installed, the real handlers
in equity.py, charting.py, etc. will override these.
"""
from __future__ import annotations

import math
import random
from datetime import datetime, timedelta

from commands.registry import register, ParsedCommand


def _require_ticker(cmd):
    if not cmd.ticker:
        raise ValueError(f"{cmd.command} requires a ticker. Example: AAPL {cmd.command} <GO>")
    return cmd.ticker


# ── DES ──
@register("DES", view="CompanyOverview")
async def des(cmd: ParsedCommand):
    t = _require_ticker(cmd)
    return {
        "profile": {
            "name": f"{t} Inc.", "symbol": t, "exchange": "NASDAQ", "sector": "Technology",
            "industry": "Consumer Electronics", "price": 189.84, "market_cap": 2_940_000_000_000,
            "year_high": 199.62, "year_low": 164.08, "ceo": "Tim Cook",
            "full_time_employees": 164000, "city": "Cupertino", "state": "CA", "country": "US",
            "ipo_date": "1980-12-12", "website": "https://apple.com",
            "description": f"This is a demo profile for {t}. Connect OpenBB API keys on Replit for live data from 32+ providers including Yahoo Finance, FMP, SEC, FRED, and more."
        },
        "metrics": {
            "pe_ratio": 31.2, "eps": 6.08, "beta": 1.24, "dividend_yield": 0.0055,
            "return_on_equity": 1.56, "revenue": 383_285_000_000, "net_income": 96_995_000_000,
            "debt_to_equity": 1.76, "price": 189.84, "market_cap": 2_940_000_000_000,
        },
    }


# ── FA ──
@register("FA", view="FinancialStatements")
async def fa(cmd: ParsedCommand):
    t = _require_ticker(cmd)
    years = ["FY2025", "FY2024", "FY2023", "FY2022", "FY2021"]
    rev = [395e9, 383e9, 394e9, 365e9, 274e9]
    return {
        "income_statement": [{"period": y, "revenue": r, "gross_profit": r * 0.44, "operating_income": r * 0.30, "net_income": r * 0.25, "ebitda": r * 0.33, "eps": round(r * 0.25 / 15.5e9, 2)} for y, r in zip(years, rev)],
        "balance_sheet": [{"period": y, "total_assets": r * 1.0, "total_debt": r * 0.3, "cash_and_equivalents": r * 0.08, "total_equity": r * 0.17, "market_cap": r * 7.5} for y, r in zip(years, rev)],
        "cash_flow": [{"period": y, "operating_cash_flow": r * 0.28, "capital_expenditure": r * -0.03, "free_cash_flow": r * 0.25} for y, r in zip(years, rev)],
        "ratios": [{"period": y, "pe_ratio": round(25 + i * 1.5, 1), "return_on_equity": round(1.4 + i * 0.05, 2), "debt_to_equity": round(1.8 - i * 0.1, 2), "current_ratio": round(1.0 + i * 0.05, 2)} for i, y in enumerate(years)],
    }


# ── RV ──
@register("RV", view="RelativeValue")
async def rv(cmd: ParsedCommand):
    t = _require_ticker(cmd)
    peers = [
        {"symbol": t, "pe_ratio": 31.2, "price_to_book": 47.5, "ev_to_ebitda": 24.1, "profit_margin": 0.25, "return_on_equity": 1.56, "market_cap": 2.94e12},
        {"symbol": "MSFT", "pe_ratio": 35.8, "price_to_book": 12.3, "ev_to_ebitda": 26.4, "profit_margin": 0.35, "return_on_equity": 0.38, "market_cap": 3.1e12},
        {"symbol": "GOOGL", "pe_ratio": 25.1, "price_to_book": 7.2, "ev_to_ebitda": 18.9, "profit_margin": 0.24, "return_on_equity": 0.28, "market_cap": 2.1e12},
        {"symbol": "AMZN", "pe_ratio": 62.3, "price_to_book": 8.5, "ev_to_ebitda": 20.7, "profit_margin": 0.07, "return_on_equity": 0.22, "market_cap": 1.9e12},
        {"symbol": "META", "pe_ratio": 28.4, "price_to_book": 8.9, "ev_to_ebitda": 16.2, "profit_margin": 0.29, "return_on_equity": 0.31, "market_cap": 1.4e12},
    ]
    return {"target": t, "profile": {"sector": "Technology"}, "peers": peers}


# ── EE ──
@register("EE", view="EarningsEstimates")
async def ee(cmd: ParsedCommand):
    t = _require_ticker(cmd)
    return {
        "consensus": [
            {"period": "Q1 2026", "estimated_eps": 1.62, "number_of_analysts": 38, "eps_high": 1.78, "eps_low": 1.48},
            {"period": "Q2 2026", "estimated_eps": 1.55, "number_of_analysts": 35, "eps_high": 1.72, "eps_low": 1.40},
            {"period": "FY 2026", "estimated_eps": 7.25, "number_of_analysts": 42, "eps_high": 7.80, "eps_low": 6.70},
        ],
        "historical": [
            {"date": "2025-10-30", "eps_actual": 1.64, "eps_estimated": 1.60},
            {"date": "2025-07-31", "eps_actual": 1.40, "eps_estimated": 1.35},
            {"date": "2025-05-01", "eps_actual": 1.53, "eps_estimated": 1.50},
        ],
    }


# ── ANR ──
@register("ANR", view="AnalystRatings")
async def anr(cmd: ParsedCommand):
    t = _require_ticker(cmd)
    firms = ["Morgan Stanley", "Goldman Sachs", "JP Morgan", "BofA Securities", "Wedbush", "Bernstein", "UBS", "Citi", "Barclays", "RBC Capital"]
    recs = []
    for f in firms:
        rating = random.choice(["Buy", "Buy", "Buy", "Overweight", "Hold", "Hold", "Sell"])
        recs.append({"firm": f, "rating": rating, "price_target": round(random.uniform(170, 230), 2), "date": "2026-02-15"})
    return {"recommendations": recs, "consensus": []}


# ── GP ──
@register("GP", view="PriceChart")
async def gp(cmd: ParsedCommand):
    t = _require_ticker(cmd)
    base_price = 180
    ohlcv = []
    for i in range(252):
        d = (datetime.now() - timedelta(days=252 - i)).strftime("%Y-%m-%d")
        o = base_price + random.gauss(0, 2)
        c = o + random.gauss(0.05, 1.5)
        h = max(o, c) + abs(random.gauss(0, 1))
        l = min(o, c) - abs(random.gauss(0, 1))
        base_price = c
        ohlcv.append({"date": d, "open": round(o, 2), "high": round(h, 2), "low": round(l, 2), "close": round(c, 2), "volume": random.randint(40_000_000, 120_000_000)})
    return {"ticker": t, "ohlcv": ohlcv, "indicators": {}}


# ── OVDV ──
@register("OVDV", view="VolSurface")
async def ovdv(cmd: ParsedCommand):
    t = _require_ticker(cmd)
    surface = []
    for days in [7, 14, 30, 60, 90, 120, 180, 365]:
        exp = (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d")
        for strike in range(150, 220, 5):
            moneyness = abs(strike - 185) / 185
            iv = 0.20 + 0.15 * moneyness + 0.05 * math.exp(-days / 180)
            surface.append({"strike": strike, "expiration": exp, "implied_volatility": round(iv, 4)})
    return {"ticker": t, "surface": surface}


# ── IMAP ──
@register("IMAP", view="HeatMap")
async def imap(cmd: ParsedCommand):
    sectors = [
        ("Technology", "XLK", 38.5), ("Financials", "XLF", 13.2),
        ("Healthcare", "XLV", 12.8), ("Consumer Disc.", "XLY", 10.1),
        ("Communication", "XLC", 8.8), ("Industrials", "XLI", 8.5),
        ("Consumer Staples", "XLP", 6.2), ("Energy", "XLE", 3.8),
        ("Materials", "XLB", 2.4), ("Real Estate", "XLRE", 2.4),
        ("Utilities", "XLU", 2.3),
    ]
    return {"sectors": [
        {
            "sector": n, "etf": e, "weight": w,
            "change_percent": round(random.uniform(-2.5, 2.5), 2),
            "price": round(random.uniform(50, 250), 2),
            "volume_ratio": round(random.uniform(0.7, 1.5), 2),
            "week_change": round(random.uniform(-5, 5), 2),
        }
        for n, e, w in sectors
    ]}


# ── PORT ──
@register("PORT", view="PortfolioView")
async def port(cmd: ParsedCommand):
    holdings = {"AAPL": 0.20, "MSFT": 0.20, "GOOGL": 0.15, "AMZN": 0.15, "JPM": 0.10, "JNJ": 0.10, "XOM": 0.05, "GLD": 0.05}
    return {
        "holdings": {t: {"ticker": t, "weight": w} for t, w in holdings.items()},
        "performance": {"annual_return": 14.32, "annual_volatility": 16.78, "sharpe_ratio": 0.854, "sortino_ratio": 1.12, "max_drawdown": -12.45},
        "var": {"var": {"95%": {"var": -2.14, "expected_shortfall": -3.21}, "99%": {"var": -3.56, "expected_shortfall": -4.82}}, "simulation_stats": {"num_simulations": 10000, "horizon_days": 10}},
        "garch": {"model": "GARCH(1,1)", "annualized_vol": 16.78, "persistence": 0.9821, "params": {"alpha": 0.0534, "beta": 0.9287}},
    }


# ── EQS ──
@register("EQS", view="EquityScreener")
async def eqs(cmd: ParsedCommand):
    stocks = [
        {"symbol": "AAPL", "pe_ratio": 31.2, "return_on_equity": 1.56, "profit_margin": 0.25, "market_cap": 2.94e12},
        {"symbol": "MSFT", "pe_ratio": 35.8, "return_on_equity": 0.38, "profit_margin": 0.35, "market_cap": 3.1e12},
        {"symbol": "JPM", "pe_ratio": 12.1, "return_on_equity": 0.15, "profit_margin": 0.32, "market_cap": 580e9},
        {"symbol": "BAC", "pe_ratio": 11.8, "return_on_equity": 0.11, "profit_margin": 0.27, "market_cap": 310e9},
        {"symbol": "JNJ", "pe_ratio": 14.2, "return_on_equity": 0.22, "profit_margin": 0.20, "market_cap": 385e9},
        {"symbol": "XOM", "pe_ratio": 13.5, "return_on_equity": 0.19, "profit_margin": 0.10, "market_cap": 460e9},
    ]
    return {"query": " ".join(cmd.args), "conditions": [], "results": stocks, "total_matches": len(stocks), "available_fields": ["pe", "roe", "market_cap", "margin"]}


# ── BTST ──
@register("BTST", view="Backtester")
async def btst(cmd: ParsedCommand):
    t = cmd.ticker or "SPY"
    return {
        "ticker": t, "strategy": "SMA Crossover",
        "optimized_params": {"fast_period": 12, "slow_period": 48},
        "performance": {"total_return": 42.5, "annual_return": 8.7, "annual_volatility": 15.2, "sharpe_ratio": 0.572, "win_rate": 54.3, "max_drawdown": -18.6, "num_trades": 87},
        "trades": [{"entry_price": 420.5, "exit_price": 435.2, "pnl_pct": 3.5}, {"entry_price": 438.1, "exit_price": 431.0, "pnl_pct": -1.62}],
        "optimization": {"generations": [], "best_fitness": 0.572},
    }


# ── WACC ──
@register("WACC", view="WACCCalculator")
async def wacc(cmd: ParsedCommand):
    t = _require_ticker(cmd)
    return {"ticker": t, "wacc": 9.42, "cost_of_equity": 10.82, "cost_of_debt": 3.45, "weight_equity": 82.3, "weight_debt": 17.7, "beta": 1.24, "risk_free_rate": 4.0, "equity_risk_premium": 5.5, "tax_rate": 21.0, "total_debt": 111_088_000_000, "market_cap": 2_940_000_000_000}


# ── CRPR ──
@register("CRPR", view="CreditRatings")
async def crpr(cmd: ParsedCommand):
    t = _require_ticker(cmd)
    return {"ticker": t, "profile": {}, "credit_metrics": {"debt_to_equity": 1.76, "interest_coverage": 29.4, "current_ratio": 0.99, "quick_ratio": 0.94, "debt_to_assets": 0.32}, "ratios_history": [], "balance_sheet": []}


# ── SPLC ──
@register("SPLC", view="SupplyChain")
async def splc(cmd: ParsedCommand):
    t = _require_ticker(cmd)
    return {
        "ticker": t,
        "geographic_revenue": [{"region": "Americas", "revenue": 169e9}, {"region": "Europe", "revenue": 94e9}, {"region": "Greater China", "revenue": 72e9}, {"region": "Japan", "revenue": 25e9}, {"region": "Rest of Asia Pacific", "revenue": 29e9}],
        "product_segments": [{"segment": "iPhone", "revenue": 200e9}, {"segment": "Mac", "revenue": 29e9}, {"segment": "iPad", "revenue": 28e9}, {"segment": "Wearables", "revenue": 39e9}, {"segment": "Services", "revenue": 85e9}],
        "competitors": [{"symbol": "MSFT"}, {"symbol": "GOOGL"}, {"symbol": "SAMSUNG"}, {"symbol": "DELL"}],
    }


# ── GMM ──
@register("GMM", view="GlobalMarket")
async def gmm(cmd: ParsedCommand):
    return {
        "equities": [
            {"name": "S&P 500", "symbol": "^GSPC", "price": 5998.74, "change_percent": 0.42},
            {"name": "NASDAQ", "symbol": "^IXIC", "price": 19432.50, "change_percent": 0.68},
            {"name": "DJIA", "symbol": "^DJI", "price": 43287.12, "change_percent": 0.15},
            {"name": "FTSE 100", "symbol": "^FTSE", "price": 8345.20, "change_percent": -0.22},
        ],
        "currencies": [
            {"name": "EUR/USD", "symbol": "EURUSD", "price": 1.0845, "change_percent": 0.12},
            {"name": "GBP/USD", "symbol": "GBPUSD", "price": 1.2678, "change_percent": -0.08},
            {"name": "USD/JPY", "symbol": "USDJPY", "price": 149.82, "change_percent": 0.35},
        ],
        "commodities": [
            {"name": "Gold", "symbol": "GC=F", "price": 2942.50, "change_percent": 0.85},
            {"name": "Crude Oil", "symbol": "CL=F", "price": 69.42, "change_percent": -1.23},
        ],
        "bonds": [{"name": "US 10Y", "symbol": "^TNX", "price": 4.28, "change_percent": 0.02}],
        "crypto": [{"name": "Bitcoin", "symbol": "BTC", "price": 92450.0, "change_percent": 2.15}, {"name": "Ethereum", "symbol": "ETH", "price": 2580.0, "change_percent": 1.42}],
    }


# ── SOVM ──
@register("SOVM", view="SovereignDebt")
async def sovm(cmd: ParsedCommand):
    return {"yield_curve": {"3m": 4.58, "6m": 4.52, "1y": 4.38, "2y": 4.22, "5y": 4.15, "10y": 4.28, "30y": 4.52}, "maturities": ["3m", "6m", "1y", "2y", "5y", "10y", "30y"], "cpi": [], "gdp": [], "treasury_history": []}


# ── WSL PREDICT ──
@register("WSL", view="PredictionMarket")
async def wsl(cmd: ParsedCommand):
    return {"events": [
        {"source": "Polymarket", "title": "Will the Fed cut rates at the March 2026 meeting?", "category": "Economics", "probability": [0.35, 0.65], "volume": 4200000, "end_date": "2026-03-19"},
        {"source": "Polymarket", "title": "Will US GDP growth exceed 3% in Q1 2026?", "category": "Economics", "probability": [0.28], "volume": 1800000, "end_date": "2026-04-30"},
        {"source": "Kalshi", "title": "Will Bitcoin reach $100K before April 2026?", "category": "Crypto", "probability": [0.62], "volume": 8500000, "end_date": "2026-04-01"},
    ], "total": 3}


# ── DINE ──
@register("DINE", view="Dine")
async def dine(cmd: ParsedCommand):
    return {"restaurants": [
        {"id": 1, "name": "Peter Luger Steak House", "city": "Brooklyn, NY", "cuisine": "Steakhouse", "price_range": "$$$$", "rating": 4.5, "review": "Classic Wall Street power lunch spot. The porterhouse is legendary.", "submitted_by": "trader_42", "created_at": "2026-01-15"},
        {"id": 2, "name": "Nobu Downtown", "city": "New York, NY", "cuisine": "Japanese", "price_range": "$$$$", "rating": 4.7, "review": "Excellent for client dinners. Black cod miso is a must-order.", "submitted_by": "pm_alpha", "created_at": "2026-01-20"},
        {"id": 3, "name": "The Capital Grille", "city": "New York, NY", "cuisine": "American", "price_range": "$$$", "rating": 4.3, "review": "Reliable for deal closings. Great wine list.", "submitted_by": "ib_analyst", "created_at": "2026-02-01"},
    ], "filters": {}, "total": 3}


# ── POSH ──
@register("POSH", view="Posh")
async def posh(cmd: ParsedCommand):
    return {"listings": [
        {"id": 1, "title": "2024 Porsche 911 GT3 RS", "description": "Shark Blue, 2,100 miles. PDK. Full PPF. Garage kept.", "category": "Vehicles", "price": 289000, "location": "Greenwich, CT", "seller": "greenwich_gp"},
        {"id": 2, "title": "Rolex Daytona 116500LN", "description": "White dial, full set, 2025 card. Unworn.", "category": "Luxury", "price": 32500, "location": "New York, NY", "seller": "timepiece_trader"},
        {"id": 3, "title": "Tribeca Loft — 3BR/2BA", "description": "2,400 sqft corner unit. Floor-to-ceiling windows. Doorman building.", "category": "Real Estate", "price": 4500000, "location": "Tribeca, NY", "seller": "re_broker_nyc"},
        {"id": 4, "title": "iPhone 16 Pro Max 256GB", "description": "Desert Titanium, sealed in box.", "category": "Electronics", "price": 1050, "location": "Chicago, IL", "seller": "tech_deals"},
    ], "categories": ["Real Estate", "Vehicles", "Luxury", "Electronics", "General", "Apparel"], "active_filter": None, "total": 4}


# ── HELP ──
@register("HELP", view="Help")
async def help_handler(cmd: ParsedCommand):
    commands = {
        "DES": {"name": "Company Description", "usage": "AAPL DES <GO>", "description": "Overview of a company."},
        "FA": {"name": "Financial Analysis", "usage": "AAPL FA <GO>", "description": "Income, balance sheet, cash flow, ratios."},
        "RV": {"name": "Relative Valuation", "usage": "AAPL RV <GO>", "description": "Peer benchmarking via KNN."},
        "EE": {"name": "Earnings Estimates", "usage": "AAPL EE <GO>", "description": "Consensus forecasts."},
        "ANR": {"name": "Analyst Recommendations", "usage": "AAPL ANR <GO>", "description": "Buy/hold/sell ratings."},
        "GP": {"name": "Price Chart", "usage": "AAPL GP <GO>", "description": "Interactive charts with indicators."},
        "OVDV": {"name": "Volatility Surface", "usage": "AAPL OVDV <GO>", "description": "3D implied vol surface."},
        "IMAP": {"name": "Market Map", "usage": "IMAP <GO>", "description": "Sector heat map."},
        "PORT": {"name": "Portfolio", "usage": "PORT <GO>", "description": "Monte Carlo VaR, GARCH stress testing."},
        "EQS": {"name": "Equity Screener", "usage": "EQS PE < 15 <GO>", "description": "Filter stocks."},
        "BTST": {"name": "Backtesting", "usage": "SPY BTST <GO>", "description": "Strategy simulation."},
        "WACC": {"name": "WACC", "usage": "AAPL WACC <GO>", "description": "Weighted average cost of capital."},
        "SPLC": {"name": "Supply Chain", "usage": "AAPL SPLC <GO>", "description": "Supplier/customer analysis."},
        "CRPR": {"name": "Credit Ratings", "usage": "AAPL CRPR <GO>", "description": "Credit risk metrics."},
        "GMM": {"name": "Global Monitor", "usage": "GMM <GO>", "description": "Cross-asset market overview."},
        "SOVM": {"name": "Sovereign Debt", "usage": "SOVM <GO>", "description": "Yield curves, CPI, GDP."},
        "WSL": {"name": "Predictions", "usage": "WSL PREDICT <GO>", "description": "Prediction market data."},
        "DINE": {"name": "Restaurants", "usage": "DINE <GO>", "description": "Restaurant reviews."},
        "POSH": {"name": "Marketplace", "usage": "POSH <GO>", "description": "Classifieds."},
        "ANALYZE": {"name": "AI Analysis", "usage": "AAPL ANALYZE <GO>", "description": "Full 16-layer quantitative analysis with dual AI synthesis."},
        "COMPARE": {"name": "Cross-Panel Compare", "usage": "COMPARE <GO>", "description": "Compare all analyzed tickers side by side."},
        "INSIDER": {"name": "Insider Trading", "usage": "AAPL INSIDER <GO>", "description": "SEC Form 4 insider transactions with sentiment."},
        "PATTERN": {"name": "Pattern Recognition", "usage": "AAPL PATTERN <GO>", "description": "Chart pattern detection with confidence scores."},
    }
    specific = cmd.args[0].upper() if cmd.args else None
    if specific and specific in commands:
        return {"mode": "detail", "command": commands[specific]}
    return {
        "mode": "overview", "commands": commands,
        "keyboard": {"yellow_keys": {"GOVT": "Government bonds", "CORP": "Corporate bonds", "EQUITY": "Equities", "CMDTY": "Commodities", "INDEX": "Indices", "CURNCY": "Currencies"}, "green_keys": {"GO": "Execute command", "MENU": "Back", "HELP": "Help"}, "red_keys": {"CANCEL": "Stop/back out"}},
        "quick_start": ["Type a ticker and press Enter for full AI analysis.", "Example: AAPL <GO> — runs 16-layer analysis + dual AI", "Example: AAPL DES <GO> — company overview", "Example: MSFT GP <GO> — price chart", "Example: AAPL INSIDER <GO> — insider trading data", "Example: COMPARE <GO> — compare analyzed tickers", "Press HELP <command> <GO> for details."],
    }
