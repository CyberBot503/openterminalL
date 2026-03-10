"""
Equity command handlers: DES, FA, RV, EE, ANR, SPLC, WACC, CRPR.

Each handler calls OpenBB's Python API and returns structured data
for the frontend to render.
"""

from __future__ import annotations

from openbb import obb

from commands.registry import register, ParsedCommand


def _require_ticker(cmd: ParsedCommand) -> str:
    if not cmd.ticker:
        raise ValueError(f"{cmd.command} requires a ticker symbol. Example: AAPL {cmd.command} <GO>")
    return cmd.ticker


def _to_records(result) -> list[dict]:
    """Convert an OBBject result to a list of dicts."""
    try:
        return result.to_df().reset_index().to_dict(orient="records")
    except Exception:
        return []


# ---------------------------------------------------------------------------
# DES — Company Description / Overview
# ---------------------------------------------------------------------------

@register("DES", view="CompanyOverview")
async def des_handler(cmd: ParsedCommand) -> dict:
    """Company description: profile, financials overview, contacts."""
    ticker = _require_ticker(cmd)

    profile = obb.equity.profile(ticker)
    profile_data = _to_records(profile)

    # Try to get key metrics overview
    try:
        metrics = obb.equity.fundamental.metrics(ticker)
        metrics_data = _to_records(metrics)
    except Exception:
        metrics_data = []

    return {
        "profile": profile_data[0] if profile_data else {},
        "metrics": metrics_data[0] if metrics_data else {},
    }


# ---------------------------------------------------------------------------
# FA — Financial Analysis (SEC filings, ratios)
# ---------------------------------------------------------------------------

@register("FA", view="FinancialStatements")
async def fa_handler(cmd: ParsedCommand) -> dict:
    """
    Financial Analysis: income statement, balance sheet, cash flow.
    Computes key ratios like EV/EBITDA using vectorized operations.
    """
    ticker = _require_ticker(cmd)

    income = obb.equity.fundamental.income(ticker, period="annual", limit=5)
    balance = obb.equity.fundamental.balance(ticker, period="annual", limit=5)
    cash_flow = obb.equity.fundamental.cash(ticker, period="annual", limit=5)

    income_df = income.to_df()
    balance_df = balance.to_df()

    # Compute ratios
    ratios = {}
    try:
        if "ebitda" in income_df.columns and "market_cap" in balance_df.columns:
            ratios["ev_ebitda"] = (
                balance_df.get("market_cap", 0)
                + balance_df.get("total_debt", 0)
                - balance_df.get("cash_and_equivalents", 0)
            ) / income_df.get("ebitda", 1)
        ratio_result = obb.equity.fundamental.ratios(ticker, period="annual", limit=5)
        ratios_data = _to_records(ratio_result)
    except Exception:
        ratios_data = []

    return {
        "income_statement": _to_records(income),
        "balance_sheet": _to_records(balance),
        "cash_flow": _to_records(cash_flow),
        "ratios": ratios_data,
        "computed_ratios": ratios,
    }


# ---------------------------------------------------------------------------
# RV — Relative Valuation (peer benchmarking via KNN)
# ---------------------------------------------------------------------------

@register("RV", view="RelativeValue")
async def rv_handler(cmd: ParsedCommand) -> dict:
    """
    Relative Valuation: peer comparison using k-nearest neighbors
    on fundamental metrics (P/E, EV/EBITDA, margins, growth).
    """
    ticker = _require_ticker(cmd)

    # Get the company's profile for sector/industry
    profile = obb.equity.profile(ticker)
    profile_data = _to_records(profile)

    # Get peer list from compare endpoint
    try:
        peers = obb.equity.compare.peers(ticker)
        peer_list = peers.to_df()["symbol"].tolist() if hasattr(peers, "to_df") else []
    except Exception:
        peer_list = []

    # Fetch fundamentals for target + peers
    all_tickers = [ticker] + peer_list[:10]
    peer_data = []

    for t in all_tickers:
        try:
            metrics = obb.equity.fundamental.metrics(t)
            m = _to_records(metrics)
            if m:
                m[0]["symbol"] = t
                peer_data.append(m[0])
        except Exception:
            continue

    return {
        "target": ticker,
        "profile": profile_data[0] if profile_data else {},
        "peers": peer_data,
        "peer_symbols": peer_list[:10],
    }


# ---------------------------------------------------------------------------
# EE — Earnings Estimates
# ---------------------------------------------------------------------------

@register("EE", view="EarningsEstimates")
async def ee_handler(cmd: ParsedCommand) -> dict:
    """Earnings estimates: consensus forecasts, revision tracking."""
    ticker = _require_ticker(cmd)

    try:
        estimates = obb.equity.estimates.consensus(ticker)
        estimates_data = _to_records(estimates)
    except Exception:
        estimates_data = []

    try:
        historical = obb.equity.estimates.historical(ticker)
        historical_data = _to_records(historical)
    except Exception:
        historical_data = []

    return {
        "consensus": estimates_data,
        "historical": historical_data,
    }


# ---------------------------------------------------------------------------
# ANR — Analyst Recommendations
# ---------------------------------------------------------------------------

@register("ANR", view="AnalystRatings")
async def anr_handler(cmd: ParsedCommand) -> dict:
    """Analyst recommendations: buy/hold/sell ratings from contributing firms."""
    ticker = _require_ticker(cmd)

    try:
        recs = obb.equity.estimates.analyst(ticker)
        recs_data = _to_records(recs)
    except Exception:
        recs_data = []

    try:
        consensus = obb.equity.estimates.consensus(ticker)
        consensus_data = _to_records(consensus)
    except Exception:
        consensus_data = []

    return {
        "recommendations": recs_data,
        "consensus": consensus_data,
    }


# ---------------------------------------------------------------------------
# SPLC — Supply Chain Analysis
# ---------------------------------------------------------------------------

@register("SPLC", view="SupplyChain")
async def splc_handler(cmd: ParsedCommand) -> dict:
    """
    Supply chain analysis: suppliers, customers, competitors.
    Revenue exposure estimates and relationship mapping.
    """
    ticker = _require_ticker(cmd)

    # Revenue by segment for geographic/product exposure
    try:
        segments = obb.equity.fundamental.revenue_per_geography(ticker)
        geo_data = _to_records(segments)
    except Exception:
        geo_data = []

    try:
        product_segments = obb.equity.fundamental.revenue_per_segment(ticker)
        product_data = _to_records(product_segments)
    except Exception:
        product_data = []

    # Peer/competitor analysis as a proxy for supply chain
    try:
        peers = obb.equity.compare.peers(ticker)
        peer_list = _to_records(peers)
    except Exception:
        peer_list = []

    return {
        "ticker": ticker,
        "geographic_revenue": geo_data,
        "product_segments": product_data,
        "competitors": peer_list,
    }


# ---------------------------------------------------------------------------
# WACC — Weighted Average Cost of Capital
# ---------------------------------------------------------------------------

@register("WACC", view="WACCCalculator")
async def wacc_handler(cmd: ParsedCommand) -> dict:
    """
    WACC calculation:
    - Cost of equity via CAPM (risk-free rate + beta * equity risk premium)
    - Cost of debt from interest expense / total debt
    - Capital structure from balance sheet
    """
    ticker = _require_ticker(cmd)

    # Get financial data
    balance = obb.equity.fundamental.balance(ticker, period="annual", limit=1)
    income = obb.equity.fundamental.income(ticker, period="annual", limit=1)
    balance_data = _to_records(balance)
    income_data = _to_records(income)

    # Get risk-free rate (10Y Treasury)
    try:
        treasury = obb.fixedincome.rate.treasury(maturity="10y")
        rf_data = _to_records(treasury)
        risk_free = rf_data[-1].get("value", 0.04) if rf_data else 0.04
    except Exception:
        risk_free = 0.04  # fallback 4%

    # Get beta
    try:
        metrics = obb.equity.fundamental.metrics(ticker)
        metrics_data = _to_records(metrics)
        beta = metrics_data[0].get("beta", 1.0) if metrics_data else 1.0
    except Exception:
        beta = 1.0

    # Compute WACC components
    b = balance_data[0] if balance_data else {}
    i = income_data[0] if income_data else {}

    total_debt = b.get("total_debt", 0) or 0
    market_cap = b.get("market_cap", 0) or 0
    total_capital = total_debt + market_cap
    interest_expense = abs(i.get("interest_expense", 0) or 0)
    tax_rate = 0.21  # corporate tax rate assumption

    cost_of_debt = (interest_expense / total_debt) if total_debt > 0 else 0
    equity_risk_premium = 0.055  # historical average ~5.5%
    cost_of_equity = risk_free + beta * equity_risk_premium

    weight_debt = total_debt / total_capital if total_capital > 0 else 0
    weight_equity = market_cap / total_capital if total_capital > 0 else 1

    wacc = (weight_equity * cost_of_equity) + (weight_debt * cost_of_debt * (1 - tax_rate))

    return {
        "ticker": ticker,
        "wacc": round(wacc * 100, 2),
        "cost_of_equity": round(cost_of_equity * 100, 2),
        "cost_of_debt": round(cost_of_debt * 100, 2),
        "weight_equity": round(weight_equity * 100, 2),
        "weight_debt": round(weight_debt * 100, 2),
        "beta": beta,
        "risk_free_rate": round(risk_free * 100, 2),
        "equity_risk_premium": round(equity_risk_premium * 100, 2),
        "tax_rate": round(tax_rate * 100, 2),
        "total_debt": total_debt,
        "market_cap": market_cap,
    }
