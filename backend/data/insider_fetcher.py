"""
Insider Trading Data Fetcher — Finnhub (primary), FMP, SEC EDGAR, OpenInsider.

Fetches Form 4 insider trading data from multiple REAL sources
and computes insider sentiment scoring.

NO FAKE/DEMO DATA — returns empty dict if all sources fail.
"""
from __future__ import annotations

import os
import logging
import asyncio
from datetime import datetime

import httpx

logger = logging.getLogger(__name__)

FMP_KEY = os.getenv("FMP_API_KEY", "")
FMP_BASE = "https://financialmodelingprep.com/stable"
FINNHUB_KEY = os.getenv("FINNHUB_API_KEY", "")
FINNHUB_BASE = "https://finnhub.io/api/v1"


async def fetch_insider_data(ticker: str) -> dict:
    """
    Fetch insider trading data from available REAL sources.

    Tries Finnhub (primary), FMP, and OpenInsider in parallel.
    Returns empty dict if no real data found (no fake/demo data).
    """
    results = await asyncio.gather(
        _fetch_finnhub(ticker),
        _fetch_fmp(ticker),
        _fetch_openinsider(ticker),
        return_exceptions=True,
    )

    transactions = []
    sources_used = []

    source_names = ["Finnhub", "FMP", "OpenInsider"]
    for i, result in enumerate(results):
        source = source_names[i]
        if isinstance(result, Exception):
            logger.warning("Failed to fetch from %s: %s", source, result)
            continue
        if result:
            transactions.extend(result)
            sources_used.append(source)
            logger.info("Got %d insider transactions from %s for %s", len(result), source, ticker)

    if not transactions:
        logger.info("No insider trading data found for %s from any source", ticker)
        return {}

    # Deduplicate by (name, date, shares)
    seen = set()
    unique = []
    for t in transactions:
        key = (
            t.get("insider_name", "").upper().strip(),
            t.get("transaction_date", ""),
            t.get("shares", 0),
        )
        if key not in seen:
            seen.add(key)
            unique.append(t)

    unique.sort(key=lambda x: x.get("transaction_date", ""), reverse=True)

    # Compute sentiment
    buys = [t for t in unique if t.get("transaction_type") == "Buy"]
    sells = [t for t in unique if t.get("transaction_type") == "Sell"]
    total_buy_value = sum(t.get("value", 0) for t in buys)
    total_sell_value = sum(t.get("value", 0) for t in sells)
    net = total_buy_value - total_sell_value

    if net > 1_000_000:
        sentiment_score, sentiment_label = 80, "Strongly Bullish"
    elif net > 0:
        sentiment_score, sentiment_label = 60, "Mildly Bullish"
    elif net > -1_000_000:
        sentiment_score, sentiment_label = 40, "Mildly Bearish"
    else:
        sentiment_score, sentiment_label = 20, "Bearish"

    cluster_buys = len(set(t.get("insider_name", "") for t in buys))

    return {
        "ticker": ticker,
        "transactions": unique[:50],
        "summary": {
            "total_buys": len(buys),
            "total_sells": len(sells),
            "total_buy_value": total_buy_value,
            "total_sell_value": total_sell_value,
            "net_value": net,
            "sentiment_score": sentiment_score,
            "sentiment_label": sentiment_label,
            "cluster_buys": cluster_buys,
            "significant_transactions": len([t for t in unique if t.get("is_significant", False)]),
        },
        "period": "Last 12 Months",
        "sources": sources_used,
    }


async def _fetch_finnhub(ticker: str) -> list[dict]:
    """Fetch from Finnhub /stock/insider-transactions (most reliable source)."""
    if not FINNHUB_KEY:
        return []

    url = f"{FINNHUB_BASE}/stock/insider-transactions"
    params = {"symbol": ticker, "token": FINNHUB_KEY}

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()
    except Exception as e:
        logger.debug("Finnhub insider fetch failed: %s", e)
        return []

    raw_txns = data.get("data", [])
    if not raw_txns:
        return []

    # Transaction code mapping:
    # P=Purchase, S=Sale, A=Award, M=Exercise, F=Tax Payment, G=Gift
    # We focus on P (purchase) and S (sale) for sentiment
    # Also include M (option exercise) as they often precede sales
    transactions = []
    for row in raw_txns:
        code = row.get("transactionCode", "")
        change = row.get("change", 0) or 0
        price = float(row.get("transactionPrice", 0) or 0)
        shares = abs(change)
        value = shares * price if price > 0 else 0

        # Map transaction codes
        if code == "P":
            trans_type = "Buy"
        elif code == "S":
            trans_type = "Sell"
        elif code == "A":
            trans_type = "Award"
        elif code == "M":
            trans_type = "Exercise"
        elif code == "F":
            trans_type = "Tax Payment"
        elif code == "G":
            trans_type = "Gift"
        else:
            trans_type = code or "Other"

        # Only include transactions with meaningful data
        # Skip derivative-only entries with no price info
        if code in ("P", "S") or (code in ("M", "A", "F") and price > 0):
            name = row.get("name", "Unknown")
            # Title case the name (Finnhub returns uppercase)
            if name.isupper():
                name = name.title()

            transactions.append({
                "insider_name": name,
                "title": "",
                "transaction_type": trans_type,
                "transaction_date": row.get("transactionDate", "")[:10],
                "shares": shares,
                "price": round(price, 2),
                "value": round(value),
                "shares_owned_after": row.get("share", 0),
                "source": "Finnhub (SEC)",
                "filing_url": f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={row.get('id', '').split('-')[0]}&type=4",
                "is_significant": value > 500_000,
            })

    return transactions


async def _fetch_fmp(ticker: str) -> list[dict]:
    """Fetch from FMP /stable/insider-trading endpoint."""
    if not FMP_KEY:
        return []

    url = f"{FMP_BASE}/insider-trading"
    params = {"symbol": ticker, "limit": "50", "apikey": FMP_KEY}

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()
    except Exception as e:
        logger.debug("FMP insider trading fetch failed: %s", e)
        return []

    if not isinstance(data, list):
        return []

    transactions = []
    for row in data:
        try:
            trans_type_raw = row.get("transactionType", "") or ""
            if "P" in trans_type_raw.upper() or "purchase" in trans_type_raw.lower() or "buy" in trans_type_raw.lower():
                trans_type = "Buy"
            elif "S" in trans_type_raw.upper() or "sale" in trans_type_raw.lower() or "sell" in trans_type_raw.lower():
                trans_type = "Sell"
            else:
                trans_type = trans_type_raw or "Unknown"

            shares = abs(int(float(row.get("securitiesTransacted", 0) or 0)))
            price = abs(float(row.get("price", 0) or 0))
            value = shares * price if price else 0

            if shares == 0 and value == 0:
                continue

            transactions.append({
                "insider_name": row.get("reportingName", row.get("reportingCik", "Unknown")),
                "title": row.get("typeOfOwner", ""),
                "transaction_type": trans_type,
                "transaction_date": (row.get("transactionDate", "") or row.get("filingDate", ""))[:10],
                "shares": shares,
                "price": round(price, 2),
                "value": round(value),
                "shares_owned_after": int(float(row.get("securitiesOwned", 0) or 0)),
                "source": "FMP",
                "filing_url": row.get("link", ""),
                "is_significant": value > 500_000,
            })
        except (ValueError, TypeError, KeyError):
            continue

    return transactions


async def _fetch_openinsider(ticker: str) -> list[dict]:
    """Fetch from OpenInsider via HTML scraping."""
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        return []

    url = f"http://openinsider.com/screener?s={ticker}&o=&pl=&ph=&st=0&fd=90&fdr=&td=0&tdr=&feession=&cession=&sidTicker=&ta=0&hession=0&iscession=1&lk="

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
            resp.raise_for_status()
            html = resp.text
    except Exception as e:
        logger.debug("OpenInsider fetch failed: %s", e)
        return []

    soup = BeautifulSoup(html, "html.parser")
    table = soup.find("table", class_="tinytable")
    if not table:
        return []

    transactions = []
    rows = table.find_all("tr")[1:]  # skip header
    for row in rows[:30]:
        cols = row.find_all("td")
        if len(cols) < 12:
            continue
        try:
            trade_type_text = cols[5].get_text(strip=True)
            is_buy = "P" in trade_type_text.upper() or "Purchase" in trade_type_text
            shares_text = cols[7].get_text(strip=True).replace(",", "").replace("+", "")
            price_text = cols[8].get_text(strip=True).replace("$", "").replace(",", "")

            shares = int(float(shares_text)) if shares_text else 0
            price = float(price_text) if price_text else 0
            value = shares * price

            transactions.append({
                "insider_name": cols[4].get_text(strip=True),
                "title": cols[3].get_text(strip=True),
                "transaction_type": "Buy" if is_buy else "Sell",
                "transaction_date": cols[1].get_text(strip=True),
                "shares": shares,
                "price": round(price, 2),
                "value": round(value),
                "source": "OpenInsider",
                "is_significant": value > 500_000,
            })
        except (ValueError, IndexError):
            continue

    return transactions
