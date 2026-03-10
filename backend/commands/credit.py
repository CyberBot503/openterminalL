"""
Credit Ratings: CRPR command.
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


@register("CRPR", view="CreditRatings")
async def crpr_handler(cmd: ParsedCommand) -> dict:
    """Credit ratings and credit risk data for a company."""
    ticker = cmd.ticker
    if not ticker:
        raise ValueError("CRPR requires a ticker. Example: AAPL CRPR <GO>")

    # Company profile for basic info
    try:
        profile = obb.equity.profile(ticker)
        profile_data = _to_records(profile)
    except Exception:
        profile_data = []

    # Financial health metrics (debt ratios, interest coverage)
    try:
        ratios = obb.equity.fundamental.ratios(ticker, period="annual", limit=5)
        ratios_data = _to_records(ratios)
    except Exception:
        ratios_data = []

    # Balance sheet for debt structure
    try:
        balance = obb.equity.fundamental.balance(ticker, period="annual", limit=3)
        balance_data = _to_records(balance)
    except Exception:
        balance_data = []

    # Extract credit-relevant metrics
    credit_metrics = {}
    if ratios_data:
        latest = ratios_data[0]
        credit_metrics = {
            "debt_to_equity": latest.get("debt_to_equity"),
            "interest_coverage": latest.get("interest_coverage"),
            "current_ratio": latest.get("current_ratio"),
            "quick_ratio": latest.get("quick_ratio"),
            "debt_to_assets": latest.get("debt_to_assets"),
        }

    return {
        "ticker": ticker,
        "profile": profile_data[0] if profile_data else {},
        "credit_metrics": credit_metrics,
        "ratios_history": ratios_data,
        "balance_sheet": balance_data,
    }
