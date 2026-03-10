"""
Lifestyle features: DINE and POSH commands.

DINE — Restaurant reviews and recommendations.
POSH — Classified ads marketplace.
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from commands.registry import register, ParsedCommand
from db.database import get_session
from db.models import Restaurant, PoshListing


# ---------------------------------------------------------------------------
# DINE — Restaurant Reviews
# ---------------------------------------------------------------------------

@register("DINE", view="Dine")
async def dine_handler(cmd: ParsedCommand) -> dict:
    """
    Restaurant reviews and recommendations.
    Filter by city, cuisine, price range, or rating.
    """
    # Parse optional filters from args
    filters = {}
    args_str = " ".join(cmd.args).lower()
    if args_str:
        filters["search"] = args_str

    async with get_session() as session:
        query = select(Restaurant).order_by(Restaurant.rating.desc()).limit(50)
        result = await session.execute(query)
        restaurants = result.scalars().all()

    items = [
        {
            "id": r.id,
            "name": r.name,
            "city": r.city,
            "cuisine": r.cuisine,
            "price_range": r.price_range,
            "rating": r.rating,
            "review": r.review,
            "submitted_by": r.submitted_by,
            "created_at": str(r.created_at),
        }
        for r in restaurants
    ]

    # If no data yet, return demo entries
    if not items:
        items = [
            {
                "id": 0,
                "name": "Peter Luger Steak House",
                "city": "Brooklyn, NY",
                "cuisine": "Steakhouse",
                "price_range": "$$$$",
                "rating": 4.5,
                "review": "Classic Wall Street power lunch spot. The porterhouse is legendary.",
                "submitted_by": "demo_user",
                "created_at": "2026-01-15",
            },
            {
                "id": 1,
                "name": "Nobu Downtown",
                "city": "New York, NY",
                "cuisine": "Japanese",
                "price_range": "$$$$",
                "rating": 4.7,
                "review": "Excellent for client dinners. Black cod miso is a must-order.",
                "submitted_by": "demo_user",
                "created_at": "2026-01-20",
            },
            {
                "id": 2,
                "name": "The Capital Grille",
                "city": "New York, NY",
                "cuisine": "American",
                "price_range": "$$$",
                "rating": 4.3,
                "review": "Reliable for deal closings. Great wine list.",
                "submitted_by": "demo_user",
                "created_at": "2026-02-01",
            },
        ]

    return {
        "restaurants": items,
        "filters": filters,
        "total": len(items),
    }


# ---------------------------------------------------------------------------
# POSH — Classifieds Marketplace
# ---------------------------------------------------------------------------

@register("POSH", view="Posh")
async def posh_handler(cmd: ParsedCommand) -> dict:
    """
    Classified ads marketplace for buying/selling items.
    Categories: Real Estate, Vehicles, Luxury, Electronics, General.
    """
    category_filter = " ".join(cmd.args).strip() if cmd.args else None

    async with get_session() as session:
        query = select(PoshListing).order_by(PoshListing.created_at.desc()).limit(50)
        if category_filter:
            query = query.where(PoshListing.category.ilike(f"%{category_filter}%"))
        result = await session.execute(query)
        listings = result.scalars().all()

    items = [
        {
            "id": l.id,
            "title": l.title,
            "description": l.description,
            "category": l.category,
            "price": l.price,
            "location": l.location,
            "seller": l.seller,
            "created_at": str(l.created_at),
        }
        for l in listings
    ]

    # Demo listings if empty
    if not items:
        items = [
            {
                "id": 0,
                "title": "2024 Porsche 911 GT3 RS",
                "description": "Shark Blue, 2,100 miles. PDK. Full PPF. Garage kept.",
                "category": "Vehicles",
                "price": 289000,
                "location": "Greenwich, CT",
                "seller": "demo_user",
                "created_at": "2026-02-10",
            },
            {
                "id": 1,
                "title": "Rolex Daytona 116500LN",
                "description": "White dial, full set, 2025 card. Unworn.",
                "category": "Luxury",
                "price": 32500,
                "location": "New York, NY",
                "seller": "demo_user",
                "created_at": "2026-02-15",
            },
            {
                "id": 2,
                "title": "Tribeca Loft — 3BR/2BA",
                "description": "2,400 sqft corner unit. Floor-to-ceiling windows. Doorman building.",
                "category": "Real Estate",
                "price": 4500000,
                "location": "Tribeca, NY",
                "seller": "demo_user",
                "created_at": "2026-02-20",
            },
            {
                "id": 3,
                "title": "iPhone 16 Pro Max 256GB",
                "description": "Desert Titanium, sealed in box.",
                "category": "Electronics",
                "price": 1050,
                "location": "Chicago, IL",
                "seller": "demo_user",
                "created_at": "2026-02-22",
            },
        ]

    categories = ["Real Estate", "Vehicles", "Luxury", "Electronics", "General", "Apparel", "Sports"]

    return {
        "listings": items,
        "categories": categories,
        "active_filter": category_filter,
        "total": len(items),
    }
