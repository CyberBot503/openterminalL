"""
Live data handlers — direct REST API calls to Polygon, Finnhub, Tiingo.
Replaces demo_handlers for commands that have real data sources.
Imported AFTER demo_handlers so @register overwrites with real versions.

Provider coverage:
  Polygon  — OHLCV, ticker details, financials
  Finnhub  — quote, profile, metrics, peers, recommendations, earnings
  Tiingo   — EOD prices (OHLCV fallback), ticker meta
  FMP      — attempted as fallback where available
"""
from __future__ import annotations

import os
import asyncio
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx

from commands.registry import register, ParsedCommand

# ---------------------------------------------------------------------------
# API Keys
# ---------------------------------------------------------------------------
FMP_KEY = os.getenv("FMP_API_KEY", "")
POLYGON_KEY = os.getenv("POLYGON_API_KEY", "")
FINNHUB_KEY = os.getenv("FINNHUB_API_KEY", "")
TIINGO_KEY = os.getenv("TIINGO_API_KEY", "")

FMP_BASE = "https://financialmodelingprep.com/stable"
POLYGON_BASE = "https://api.polygon.io"
FINNHUB_BASE = "https://finnhub.io/api/v1"
TIINGO_BASE = "https://api.tiingo.com"

_TIMEOUT = httpx.Timeout(15.0, connect=10.0)


def _require_ticker(cmd: ParsedCommand) -> str:
    if not cmd.ticker:
        raise ValueError(f"{cmd.command} requires a ticker. Example: AAPL {cmd.command} <GO>")
    return cmd.ticker


# ---------------------------------------------------------------------------
# HTTP helpers
# ---------------------------------------------------------------------------

async def _fmp_get(path: str, params: dict | None = None) -> Any:
    p = {"apikey": FMP_KEY}
    if params:
        p.update(params)
    async with httpx.AsyncClient(timeout=_TIMEOUT) as c:
        r = await c.get(f"{FMP_BASE}{path}", params=p)
        r.raise_for_status()
        return r.json()


async def _polygon_get(path: str, params: dict | None = None) -> Any:
    p = {"apiKey": POLYGON_KEY}
    if params:
        p.update(params)
    async with httpx.AsyncClient(timeout=_TIMEOUT) as c:
        r = await c.get(f"{POLYGON_BASE}{path}", params=p)
        r.raise_for_status()
        return r.json()


async def _finnhub_get(path: str, params: dict | None = None) -> Any:
    p = {"token": FINNHUB_KEY}
    if params:
        p.update(params)
    async with httpx.AsyncClient(timeout=_TIMEOUT) as c:
        r = await c.get(f"{FINNHUB_BASE}{path}", params=p)
        r.raise_for_status()
        return r.json()


async def _tiingo_get(path: str, params: dict | None = None) -> Any:
    headers = {"Content-Type": "application/json", "Authorization": f"Token {TIINGO_KEY}"}
    async with httpx.AsyncClient(timeout=_TIMEOUT) as c:
        r = await c.get(f"{TIINGO_BASE}{path}", headers=headers, params=params or {})
        r.raise_for_status()
        return r.json()


def _safe(val, default=0):
    """Return val if truthy number, else default."""
    if val is None:
        return default
    try:
        return float(val)
    except (ValueError, TypeError):
        return default


# ---------------------------------------------------------------------------
# GP — Price Chart (OHLCV)
# Primary: Polygon  |  Fallback: Tiingo
# ---------------------------------------------------------------------------

@register("GP", view="PriceChart")
async def gp(cmd: ParsedCommand):
    t = _require_ticker(cmd)
    ohlcv = await _gp_polygon(t)
    if not ohlcv:
        ohlcv = await _gp_tiingo(t)
    if not ohlcv:
        raise ValueError(f"Could not fetch price data for {t}")
    return {"ticker": t, "ohlcv": ohlcv, "indicators": {}}


async def _gp_polygon(ticker: str) -> list[dict] | None:
    try:
        end = datetime.now().strftime("%Y-%m-%d")
        start = (datetime.now() - timedelta(days=365)).strftime("%Y-%m-%d")
        data = await _polygon_get(
            f"/v2/aggs/ticker/{ticker}/range/1/day/{start}/{end}",
            {"adjusted": "true", "sort": "asc", "limit": "365"},
        )
        results = data.get("results", [])
        if not results:
            return None
        rows = []
        for bar in results:
            ts = bar["t"] / 1000
            rows.append({
                "date": datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d"),
                "open": bar["o"], "high": bar["h"], "low": bar["l"],
                "close": bar["c"], "volume": bar.get("v", 0),
            })
        return rows
    except Exception:
        return None


async def _gp_tiingo(ticker: str) -> list[dict] | None:
    try:
        end = datetime.now().strftime("%Y-%m-%d")
        start = (datetime.now() - timedelta(days=365)).strftime("%Y-%m-%d")
        data = await _tiingo_get(
            f"/tiingo/daily/{ticker}/prices",
            {"startDate": start, "endDate": end},
        )
        if not isinstance(data, list) or not data:
            return None
        rows = []
        for bar in data:
            rows.append({
                "date": bar["date"][:10],
                "open": bar["open"], "high": bar["high"], "low": bar["low"],
                "close": bar["close"], "volume": bar.get("volume", 0),
            })
        return rows
    except Exception:
        return None


# ---------------------------------------------------------------------------
# DES — Company Overview
# Primary: FMP /stable/profile  |  Supplementary: Finnhub metrics
# ---------------------------------------------------------------------------

@register("DES", view="CompanyOverview")
async def des(cmd: ParsedCommand):
    t = _require_ticker(cmd)

    fmp_task = _fmp_get("/profile", {"symbol": t})
    fh_metrics_task = _finnhub_get("/stock/metric", {"symbol": t, "metric": "all"})

    fmp_raw, fh_met = await asyncio.gather(
        fmp_task, fh_metrics_task, return_exceptions=True,
    )

    # FMP profile is the richest source
    if isinstance(fmp_raw, list) and fmp_raw:
        p = fmp_raw[0]
    elif isinstance(fmp_raw, dict) and "symbol" in fmp_raw:
        p = fmp_raw
    else:
        p = {}

    range_str = p.get("range", "0-0") or "0-0"
    range_parts = range_str.split("-")

    profile = {
        "name": p.get("companyName", f"{t} Inc."),
        "symbol": t,
        "exchange": p.get("exchangeFullName", p.get("exchange", "")),
        "sector": p.get("sector", ""),
        "industry": p.get("industry", ""),
        "price": _safe(p.get("price")),
        "market_cap": _safe(p.get("marketCap")),
        "year_high": _safe(range_parts[-1]) if len(range_parts) >= 2 else 0,
        "year_low": _safe(range_parts[0]) if range_parts else 0,
        "ceo": p.get("ceo", ""),
        "full_time_employees": int(p.get("fullTimeEmployees", 0) or 0),
        "city": p.get("city", ""),
        "state": p.get("state", ""),
        "country": p.get("country", ""),
        "ipo_date": p.get("ipoDate", ""),
        "website": p.get("website", ""),
        "description": p.get("description", ""),
    }

    # Enrich with Finnhub metrics where FMP is lacking
    m = fh_met.get("metric", {}) if isinstance(fh_met, dict) else {}

    # Compute P/E from multiple sources
    pe_raw = _safe(p.get("pe")) or _safe(m.get("peNormalizedAnnual")) or _safe(m.get("peTTM"))
    eps_raw = _safe(p.get("eps")) or _safe(m.get("epsNormalizedAnnual")) or _safe(m.get("epsTTM"))
    price_raw = _safe(p.get("price"))

    # If no PE from APIs, compute from price/EPS
    if not pe_raw and eps_raw and eps_raw != 0 and price_raw:
        pe_raw = round(price_raw / eps_raw, 2)

    metrics = {
        "pe_ratio": pe_raw,
        "eps": eps_raw,
        "beta": _safe(p.get("beta")) or _safe(m.get("beta")),
        "dividend_yield": _safe(p.get("lastDividend")) / price_raw if price_raw else 0,
        "return_on_equity": _safe(m.get("roeTTM")) / 100 if _safe(m.get("roeTTM")) else 0,
        "revenue": _safe(m.get("revenuePerShareTTM", 0)) * _safe(p.get("fullTimeEmployees", 0)),
        "net_income": 0,
        "debt_to_equity": _safe(m.get("totalDebt/totalEquityAnnual")),
        "price": price_raw,
        "market_cap": _safe(p.get("marketCap")),
        "pb_ratio": _safe(m.get("pbAnnual")) or _safe(m.get("pbTTM")),
        "ps_ratio": _safe(m.get("psTTM")),
        "ev_to_ebitda": _safe(m.get("currentEv/freeCashFlowAnnual")),
        "roe_ttm": _safe(m.get("roeTTM")),
        "roa_ttm": _safe(m.get("roaTTM")),
        "gross_margin": _safe(m.get("grossMarginTTM")),
        "net_margin": _safe(m.get("netProfitMarginTTM")),
        "52w_high": _safe(m.get("52WeekHigh")),
        "52w_low": _safe(m.get("52WeekLow")),
        "52w_high_date": m.get("52WeekHighDate", "") if isinstance(m, dict) else "",
        "52w_low_date": m.get("52WeekLowDate", "") if isinstance(m, dict) else "",
    }

    return {"profile": profile, "metrics": metrics}


# ---------------------------------------------------------------------------
# FA — Financial Statements
# Primary: FMP /stable/  |  Fallback: Polygon vX/reference/financials
# ---------------------------------------------------------------------------

@register("FA", view="FinancialStatements")
async def fa(cmd: ParsedCommand):
    t = _require_ticker(cmd)
    limit = "5"

    inc_task = _fmp_get("/income-statement", {"symbol": t, "limit": limit})
    bal_task = _fmp_get("/balance-sheet-statement", {"symbol": t, "limit": limit})
    cf_task = _fmp_get("/cash-flow-statement", {"symbol": t, "limit": limit})

    inc_raw, bal_raw, cf_raw = await asyncio.gather(
        inc_task, bal_task, cf_task, return_exceptions=True,
    )

    # If FMP failed, fall back to Polygon
    if not isinstance(inc_raw, list) or not inc_raw:
        return await _fa_polygon(t)

    income = []
    for row in inc_raw:
        income.append({
            "period": row.get("calendarYear", row.get("date", "")[:4]),
            "revenue": _safe(row.get("revenue")),
            "gross_profit": _safe(row.get("grossProfit")),
            "operating_income": _safe(row.get("operatingIncome")),
            "net_income": _safe(row.get("netIncome")),
            "ebitda": _safe(row.get("ebitda")),
            "eps": _safe(row.get("eps")),
        })

    balance = []
    if isinstance(bal_raw, list):
        for row in bal_raw:
            balance.append({
                "period": row.get("calendarYear", row.get("date", "")[:4]),
                "total_assets": _safe(row.get("totalAssets")),
                "total_debt": _safe(row.get("totalDebt")),
                "cash_and_equivalents": _safe(row.get("cashAndCashEquivalents")),
                "total_equity": _safe(row.get("totalStockholdersEquity")),
                "market_cap": 0,
            })

    cashflow_list = []
    if isinstance(cf_raw, list):
        for row in cf_raw:
            cashflow_list.append({
                "period": row.get("calendarYear", row.get("date", "")[:4]),
                "operating_cash_flow": _safe(row.get("operatingCashFlow")),
                "capital_expenditure": _safe(row.get("capitalExpenditure")),
                "free_cash_flow": _safe(row.get("freeCashFlow")),
            })

    # Get current price for P/E computation
    cur_price = 0
    try:
        fh_quote = await _finnhub_get("/quote", {"symbol": t})
        if isinstance(fh_quote, dict) and fh_quote.get("c"):
            cur_price = _safe(fh_quote["c"])
    except Exception:
        pass

    # Compute ratios from income + balance
    ratios = []
    for i, inc_row in enumerate(income):
        ni = inc_row["net_income"]
        eps_val = inc_row.get("eps", 0)
        eq = balance[i]["total_equity"] if i < len(balance) else 0
        td = balance[i]["total_debt"] if i < len(balance) else 0
        pe = round(cur_price / eps_val, 2) if eps_val and cur_price else 0
        ratios.append({
            "period": inc_row["period"],
            "pe_ratio": pe,
            "return_on_equity": round(ni / eq, 2) if eq else 0,
            "debt_to_equity": round(td / eq, 2) if eq else 0,
            "current_ratio": 0,
        })

    return {
        "income_statement": income,
        "balance_sheet": balance,
        "cash_flow": cashflow_list,
        "ratios": ratios,
    }


async def _fa_polygon(ticker: str) -> dict:
    """Fallback: Polygon financials."""
    try:
        data = await _polygon_get(
            "/vX/reference/financials",
            {"ticker": ticker, "limit": "5", "timeframe": "annual", "order": "desc"},
        )
        results = data.get("results", [])
    except Exception:
        results = []

    if not results:
        raise ValueError(f"Could not fetch financials for {ticker}")

    income, balance, cashflow, ratios = [], [], [], []

    for fin in results:
        period = f"FY{fin.get('fiscal_year', '')}"
        inc = fin.get("financials", {}).get("income_statement", {})
        bal = fin.get("financials", {}).get("balance_sheet", {})
        cf = fin.get("financials", {}).get("cash_flow_statement", {})

        rev = _safe(inc.get("revenues", {}).get("value"))
        ni = _safe(inc.get("net_income_loss", {}).get("value"))
        eps_val = _safe(inc.get("basic_earnings_per_share", {}).get("value"))

        income.append({
            "period": period, "revenue": rev,
            "gross_profit": _safe(inc.get("gross_profit", {}).get("value")),
            "operating_income": _safe(inc.get("operating_income_loss", {}).get("value")),
            "net_income": ni, "ebitda": _safe(inc.get("operating_income_loss", {}).get("value")),
            "eps": eps_val,
        })

        ta = _safe(bal.get("assets", {}).get("value"))
        td = _safe(bal.get("long_term_debt", {}).get("value"))
        eq = _safe(bal.get("equity", {}).get("value"))

        balance.append({
            "period": period, "total_assets": ta, "total_debt": td,
            "cash_and_equivalents": _safe(bal.get("cash", {}).get("value")),
            "total_equity": eq, "market_cap": 0,
        })

        ocf = _safe(cf.get("net_cash_flow_from_operating_activities", {}).get("value"))
        capex = _safe(cf.get("net_cash_flow_from_investing_activities", {}).get("value"))
        cashflow.append({
            "period": period, "operating_cash_flow": ocf,
            "capital_expenditure": capex, "free_cash_flow": ocf + capex,
        })

        ratios.append({
            "period": period, "pe_ratio": 0,
            "return_on_equity": round(ni / eq, 2) if eq else 0,
            "debt_to_equity": round(td / eq, 2) if eq else 0,
            "current_ratio": 0,
        })

    return {"income_statement": income, "balance_sheet": balance,
            "cash_flow": cashflow, "ratios": ratios}


# ---------------------------------------------------------------------------
# ANR — Analyst Ratings
# Primary: FMP /stable/grades  |  Fallback: Finnhub /stock/recommendation
# ---------------------------------------------------------------------------

@register("ANR", view="AnalystRatings")
async def anr(cmd: ParsedCommand):
    t = _require_ticker(cmd)

    # Try FMP grades first (individual firm ratings)
    recs = await _anr_fmp(t)
    if not recs:
        recs = await _anr_finnhub(t)

    return {"recommendations": recs or [], "consensus": []}


async def _anr_fmp(ticker: str) -> list[dict] | None:
    try:
        data = await _fmp_get("/grades", {"symbol": ticker, "limit": "15"})
        if not isinstance(data, list) or not data:
            return None
        recs = []
        seen = set()
        for row in data:
            firm = row.get("gradingCompany", "Unknown")
            if firm in seen:
                continue
            seen.add(firm)
            recs.append({
                "firm": firm,
                "rating": row.get("newGrade", row.get("previousGrade", "Hold")),
                "price_target": 0,
                "date": row.get("date", ""),
            })
            if len(recs) >= 10:
                break
        return recs
    except Exception:
        return None


async def _anr_finnhub(ticker: str) -> list[dict] | None:
    try:
        data = await _finnhub_get("/stock/recommendation", {"symbol": ticker})
        if not isinstance(data, list) or not data:
            return None
        recs = []
        for row in data[:10]:
            buy = row.get("buy", 0) or 0
            hold = row.get("hold", 0) or 0
            sell = row.get("sell", 0) or 0
            sb = row.get("strongBuy", 0) or 0
            total = buy + hold + sell + sb
            if total == 0:
                continue
            best = max([("Buy", buy), ("Hold", hold), ("Sell", sell),
                       ("Strong Buy", sb)], key=lambda x: x[1])
            recs.append({
                "firm": f"Consensus ({row.get('period', '')})",
                "rating": best[0], "price_target": 0,
                "date": row.get("period", ""),
            })
        return recs
    except Exception:
        return None


# ---------------------------------------------------------------------------
# EE — Earnings Estimates
# Primary: FMP /stable/analyst-estimates + Finnhub /stock/earnings
# ---------------------------------------------------------------------------

@register("EE", view="EarningsEstimates")
async def ee(cmd: ParsedCommand):
    t = _require_ticker(cmd)

    fmp_task = _fmp_get("/analyst-estimates", {"symbol": t, "limit": "4"})
    fh_task = _finnhub_get("/stock/earnings", {"symbol": t})

    fmp_raw, fh_raw = await asyncio.gather(fmp_task, fh_task, return_exceptions=True)

    # FMP for forward estimates
    consensus = []
    if isinstance(fmp_raw, list):
        for row in fmp_raw[:4]:
            consensus.append({
                "period": row.get("date", "")[:7],
                "estimated_eps": _safe(row.get("estimatedEpsAvg")),
                "number_of_analysts": int(_safe(row.get("numberAnalystEstimatedEps"))),
                "eps_high": _safe(row.get("estimatedEpsHigh")),
                "eps_low": _safe(row.get("estimatedEpsLow")),
            })

    # Finnhub for historical actuals
    historical = []
    if isinstance(fh_raw, list):
        for row in fh_raw[:4]:
            historical.append({
                "date": row.get("period", ""),
                "eps_actual": _safe(row.get("actual")),
                "eps_estimated": _safe(row.get("estimate")),
            })

    # If FMP estimates were empty, build consensus from Finnhub
    if not consensus and historical:
        for h in historical:
            consensus.append({
                "period": h["date"], "estimated_eps": h["eps_estimated"],
                "number_of_analysts": 0, "eps_high": 0, "eps_low": 0,
            })

    return {"consensus": consensus, "historical": historical}


# ---------------------------------------------------------------------------
# RV — Relative Valuation (Peer Comparison)
# Finnhub /stock/peers + Finnhub quote/metrics for each
# ---------------------------------------------------------------------------

@register("RV", view="RelativeValue")
async def rv(cmd: ParsedCommand):
    t = _require_ticker(cmd)

    # Get peers
    try:
        peer_list = await _finnhub_get("/stock/peers", {"symbol": t})
        if not isinstance(peer_list, list):
            peer_list = [t]
    except Exception:
        peer_list = [t]

    # Limit to 5 + target
    all_symbols = []
    seen = set()
    for s in peer_list:
        if s not in seen and len(all_symbols) < 5:
            all_symbols.append(s)
            seen.add(s)

    if t not in seen:
        all_symbols.insert(0, t)

    # Get profiles for all
    tasks = [_finnhub_get("/stock/profile2", {"symbol": s}) for s in all_symbols]
    metric_tasks = [_finnhub_get("/stock/metric", {"symbol": s, "metric": "all"}) for s in all_symbols]
    results = await asyncio.gather(*tasks, *metric_tasks, return_exceptions=True)

    profiles = results[:len(all_symbols)]
    metrics_list = results[len(all_symbols):]

    sector = ""
    peers = []
    for i, sym in enumerate(all_symbols):
        prof = profiles[i] if isinstance(profiles[i], dict) else {}
        met = metrics_list[i].get("metric", {}) if isinstance(metrics_list[i], dict) else {}

        if sym == t:
            sector = prof.get("finnhubIndustry", "Technology")

        peers.append({
            "symbol": sym,
            "pe_ratio": _safe(met.get("peNormalizedAnnual")),
            "price_to_book": _safe(met.get("pbAnnual")),
            "ev_to_ebitda": _safe(met.get("currentEv/freeCashFlowAnnual")),
            "profit_margin": _safe(met.get("netProfitMarginTTM")) / 100 if met.get("netProfitMarginTTM") else 0,
            "return_on_equity": _safe(met.get("roeTTM")) / 100 if met.get("roeTTM") else 0,
            "market_cap": _safe(prof.get("marketCapitalization", 0)) * 1_000_000,
        })

    return {"target": t, "profile": {"sector": sector}, "peers": peers}


# ---------------------------------------------------------------------------
# IMAP — Sector Heat Map
# Finnhub quotes for sector ETFs
# ---------------------------------------------------------------------------

_SECTOR_ETFS = [
    ("Technology", "XLK", 38.5),
    ("Financials", "XLF", 13.2),
    ("Healthcare", "XLV", 12.8),
    ("Consumer Disc.", "XLY", 10.1),
    ("Communication", "XLC", 8.8),
    ("Industrials", "XLI", 8.5),
    ("Consumer Staples", "XLP", 6.2),
    ("Energy", "XLE", 3.8),
    ("Materials", "XLB", 2.4),
    ("Real Estate", "XLRE", 2.4),
    ("Utilities", "XLU", 2.3),
]


@register("IMAP", view="HeatMap")
async def imap(cmd: ParsedCommand):
    etf_symbols = [e for _, e, _ in _SECTOR_ETFS]
    tasks = [_finnhub_get("/quote", {"symbol": e}) for e in etf_symbols]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    sectors = []
    for (name, etf, weight), res in zip(_SECTOR_ETFS, results):
        if isinstance(res, dict) and "c" in res and res["c"]:
            sectors.append({
                "sector": name, "etf": etf, "weight": weight,
                "change_percent": round(_safe(res.get("dp")), 2),
                "price": _safe(res.get("c")),
                "volume_ratio": 1.0,
                "week_change": round(_safe(res.get("dp")), 2),
            })

    if not sectors:
        raise ValueError("Could not fetch sector data")

    return {"sectors": sectors}


# ---------------------------------------------------------------------------
# GMM — Global Market Monitor
# Finnhub quotes for ETF proxies + Tiingo for broader coverage
# ---------------------------------------------------------------------------

@register("GMM", view="GlobalMarket")
async def gmm(cmd: ParsedCommand):
    # Use ETF proxies since index quotes require paid Finnhub plan
    equity_syms = [("S&P 500", "SPY"), ("NASDAQ 100", "QQQ"), ("Dow Jones", "DIA"), ("Russell 2000", "IWM")]
    crypto_syms = [("Bitcoin", "IBIT"), ("Ethereum", "ETHA")]

    all_syms = [s for _, s in equity_syms + crypto_syms]
    tasks = [_finnhub_get("/quote", {"symbol": s}) for s in all_syms]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    equities = []
    for i, (name, sym) in enumerate(equity_syms):
        r = results[i]
        if isinstance(r, dict) and r.get("c"):
            equities.append({
                "name": name, "symbol": sym,
                "price": _safe(r.get("c")),
                "change_percent": round(_safe(r.get("dp")), 2),
            })

    crypto = []
    for i, (name, sym) in enumerate(crypto_syms):
        idx = len(equity_syms) + i
        r = results[idx]
        if isinstance(r, dict) and r.get("c"):
            crypto.append({
                "name": name, "symbol": sym,
                "price": _safe(r.get("c")),
                "change_percent": round(_safe(r.get("dp")), 2),
            })

    # Sector ETFs for broader market
    currencies = []
    commodities = []
    bonds = []

    # Treasury via Tiingo (approximate 10Y yield from TLT ETF)
    try:
        tlt = await _finnhub_get("/quote", {"symbol": "TLT"})
        if isinstance(tlt, dict) and tlt.get("c"):
            bonds.append({
                "name": "20+ Year Treasury ETF",
                "symbol": "TLT",
                "price": _safe(tlt.get("c")),
                "change_percent": round(_safe(tlt.get("dp")), 2),
            })
    except Exception:
        pass

    # Gold and Oil ETFs
    try:
        comm_syms = [("Gold", "GLD"), ("Crude Oil", "USO")]
        comm_tasks = [_finnhub_get("/quote", {"symbol": s}) for _, s in comm_syms]
        comm_results = await asyncio.gather(*comm_tasks, return_exceptions=True)
        for (name, sym), r in zip(comm_syms, comm_results):
            if isinstance(r, dict) and r.get("c"):
                commodities.append({
                    "name": name, "symbol": sym,
                    "price": _safe(r.get("c")),
                    "change_percent": round(_safe(r.get("dp")), 2),
                })
    except Exception:
        pass

    # USD index via UUP
    try:
        uup = await _finnhub_get("/quote", {"symbol": "UUP"})
        if isinstance(uup, dict) and uup.get("c"):
            currencies.append({
                "name": "US Dollar Index",
                "symbol": "UUP",
                "price": _safe(uup.get("c")),
                "change_percent": round(_safe(uup.get("dp")), 2),
            })
    except Exception:
        pass

    return {
        "equities": equities,
        "currencies": currencies,
        "commodities": commodities,
        "bonds": bonds,
        "crypto": crypto,
    }


# ---------------------------------------------------------------------------
# WACC — Weighted Average Cost of Capital
# Polygon financials + Finnhub metrics
# ---------------------------------------------------------------------------

@register("WACC", view="WACCCalculator")
async def wacc(cmd: ParsedCommand):
    t = _require_ticker(cmd)

    met_task = _finnhub_get("/stock/metric", {"symbol": t, "metric": "all"})
    prof_task = _finnhub_get("/stock/profile2", {"symbol": t})
    fin_task = _polygon_get("/vX/reference/financials",
                            {"ticker": t, "limit": "1", "timeframe": "annual"})

    met_raw, prof_raw, fin_raw = await asyncio.gather(
        met_task, prof_task, fin_task, return_exceptions=True,
    )

    m = met_raw.get("metric", {}) if isinstance(met_raw, dict) else {}
    p = prof_raw if isinstance(prof_raw, dict) else {}

    beta = _safe(m.get("beta"), 1.0)
    mkt_cap = _safe(p.get("marketCapitalization", 0)) * 1_000_000

    total_debt = 0
    if isinstance(fin_raw, dict):
        results = fin_raw.get("results", [])
        if results:
            bal = results[0].get("financials", {}).get("balance_sheet", {})
            total_debt = _safe(bal.get("long_term_debt", {}).get("value", 0))

    risk_free = 4.25
    erp = 5.5
    tax_rate = 21.0
    cost_of_equity = round(risk_free + beta * erp, 2)
    cost_of_debt = 4.5

    total_capital = mkt_cap + total_debt
    we = round((mkt_cap / total_capital * 100) if total_capital else 50, 1)
    wd = round(100 - we, 1)

    wacc_val = round(
        (we / 100) * cost_of_equity + (wd / 100) * cost_of_debt * (1 - tax_rate / 100), 2
    )

    return {
        "ticker": t, "wacc": wacc_val, "cost_of_equity": cost_of_equity,
        "cost_of_debt": cost_of_debt, "weight_equity": we, "weight_debt": wd,
        "beta": beta, "risk_free_rate": risk_free, "equity_risk_premium": erp,
        "tax_rate": tax_rate, "total_debt": total_debt, "market_cap": mkt_cap,
    }


# ---------------------------------------------------------------------------
# CRPR — Credit Ratings / Metrics
# Finnhub metrics + Polygon financials
# ---------------------------------------------------------------------------

@register("CRPR", view="CreditRatings")
async def crpr(cmd: ParsedCommand):
    t = _require_ticker(cmd)

    met_task = _finnhub_get("/stock/metric", {"symbol": t, "metric": "all"})
    fin_task = _polygon_get("/vX/reference/financials",
                            {"ticker": t, "limit": "1", "timeframe": "annual"})

    met_raw, fin_raw = await asyncio.gather(met_task, fin_task, return_exceptions=True)

    m = met_raw.get("metric", {}) if isinstance(met_raw, dict) else {}

    debt_to_equity = _safe(m.get("totalDebt/totalEquityAnnual"))
    current_ratio = _safe(m.get("currentRatioAnnual"))
    quick_ratio = _safe(m.get("quickRatioAnnual"))

    interest_coverage = 0
    debt_to_assets = 0
    if isinstance(fin_raw, dict):
        results = fin_raw.get("results", [])
        if results:
            bal = results[0].get("financials", {}).get("balance_sheet", {})
            inc = results[0].get("financials", {}).get("income_statement", {})
            ta = _safe(bal.get("assets", {}).get("value", 0))
            td = _safe(bal.get("long_term_debt", {}).get("value", 0))
            oi = _safe(inc.get("operating_income_loss", {}).get("value", 0))
            ie = _safe(inc.get("interest_expense_operating", {}).get("value", 0))
            if ta:
                debt_to_assets = round(td / ta, 4)
            if ie and ie != 0:
                interest_coverage = round(abs(oi / ie), 1)

    return {
        "ticker": t, "profile": {},
        "credit_metrics": {
            "debt_to_equity": debt_to_equity,
            "interest_coverage": interest_coverage,
            "current_ratio": current_ratio,
            "quick_ratio": quick_ratio,
            "debt_to_assets": debt_to_assets,
        },
        "ratios_history": [], "balance_sheet": [],
    }


# ---------------------------------------------------------------------------
# SPLC — Supply Chain / Revenue Breakdown
# Finnhub peers
# ---------------------------------------------------------------------------

@register("SPLC", view="SupplyChain")
async def splc(cmd: ParsedCommand):
    t = _require_ticker(cmd)

    peers_task = _finnhub_get("/stock/peers", {"symbol": t})
    fin_task = _polygon_get("/vX/reference/financials",
                            {"ticker": t, "limit": "1", "timeframe": "annual"})

    peers_raw, fin_raw = await asyncio.gather(peers_task, fin_task, return_exceptions=True)

    competitors = []
    if isinstance(peers_raw, list):
        for p in peers_raw[:5]:
            if p != t:
                competitors.append({"symbol": p})

    # Try to extract revenue from Polygon financials
    geographic = []
    product_segments = []

    if isinstance(fin_raw, dict):
        results = fin_raw.get("results", [])
        if results:
            inc = results[0].get("financials", {}).get("income_statement", {})
            total_rev = _safe(inc.get("revenues", {}).get("value", 0))
            if total_rev:
                # Approximate geographic split (actual data would need segment filings)
                geographic = [{"region": "Total Revenue", "revenue": total_rev}]

    return {
        "ticker": t,
        "geographic_revenue": geographic,
        "product_segments": product_segments,
        "competitors": competitors,
    }


# ---------------------------------------------------------------------------
# EQS — Equity Screener
# Polygon /v3/reference/tickers
# ---------------------------------------------------------------------------

@register("EQS", view="EquityScreener")
async def eqs(cmd: ParsedCommand):
    params = {"market": "stocks", "active": "true", "limit": "20",
              "order": "desc", "sort": "market_cap"}

    try:
        data = await _polygon_get("/v3/reference/tickers", params)
        tickers = data.get("results", [])
    except Exception:
        tickers = []

    results = []
    for row in tickers[:20]:
        results.append({
            "symbol": row.get("ticker", ""),
            "pe_ratio": 0,
            "return_on_equity": 0,
            "profit_margin": 0,
            "market_cap": 0,
        })

    return {
        "query": " ".join(cmd.args),
        "conditions": [],
        "results": results,
        "total_matches": len(results),
        "available_fields": ["pe", "roe", "market_cap", "margin"],
    }


# ---------------------------------------------------------------------------
# SOVM — Sovereign Debt / Treasury Yields
# FMP /stable/treasury
# ---------------------------------------------------------------------------

@register("SOVM", view="SovereignDebt")
async def sovm(cmd: ParsedCommand):
    curve = {}
    try:
        data = await _fmp_get("/treasury", {"limit": "1"})
        if isinstance(data, list) and data:
            t = data[0]
            curve = {
                "3m": _safe(t.get("month3")), "6m": _safe(t.get("month6")),
                "1y": _safe(t.get("year1")), "2y": _safe(t.get("year2")),
                "5y": _safe(t.get("year5")), "10y": _safe(t.get("year10")),
                "30y": _safe(t.get("year30")),
            }
    except Exception:
        pass

    data_unavailable = False
    if not curve:
        curve = {"3m": 0, "6m": 0, "1y": 0, "2y": 0, "5y": 0, "10y": 0, "30y": 0}
        data_unavailable = True

    result = {
        "yield_curve": curve,
        "maturities": ["3m", "6m", "1y", "2y", "5y", "10y", "30y"],
        "cpi": [], "gdp": [], "treasury_history": [],
    }
    if data_unavailable:
        result["data_unavailable"] = True
        result["message"] = "Treasury yield data is currently unavailable from FMP API."

    return result
