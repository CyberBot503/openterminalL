"""
News Sentiment Engine — Aggregate sentiment from news sources.

Computes weighted sentiment average, news volume anomaly,
and sentiment momentum shift for use in the ML meta-model.
"""
from __future__ import annotations

import numpy as np
from datetime import datetime, timedelta


async def compute_news_sentiment(
    ticker: str,
    articles: list[dict] | None = None,
) -> dict:
    """
    Compute aggregate news sentiment metrics.

    Args:
        ticker: Stock ticker.
        articles: List of news article dicts with 'headline', 'sentiment', 'datetime'.
                  If None, returns demo data.

    Returns:
        Dict with sentiment scores, volume, momentum.
    """
    if not articles or len(articles) == 0:
        return _demo_sentiment(ticker)

    # --- Compute sentiment scores ---
    sentiments = []
    recent_sentiments = []
    older_sentiments = []
    now = datetime.now()

    for article in articles:
        # Sentiment from headline keywords if not provided
        sent = article.get("sentiment", 0)
        if sent == 0:
            sent = _keyword_sentiment(article.get("headline", ""))

        sentiments.append(sent)

        # Split by recency
        try:
            dt_str = article.get("datetime", "")
            if isinstance(dt_str, str) and dt_str:
                dt = datetime.strptime(dt_str[:10], "%Y-%m-%d")
                if (now - dt).days <= 3:
                    recent_sentiments.append(sent)
                else:
                    older_sentiments.append(sent)
        except (ValueError, TypeError):
            recent_sentiments.append(sent)

    avg_sentiment = float(np.mean(sentiments)) if sentiments else 0.0
    recent_avg = float(np.mean(recent_sentiments)) if recent_sentiments else avg_sentiment
    older_avg = float(np.mean(older_sentiments)) if older_sentiments else avg_sentiment

    # Momentum = recent - older (positive = improving)
    momentum = recent_avg - older_avg

    # Volume anomaly (is news volume unusually high?)
    n_articles = len(articles)
    typical_weekly = 10  # baseline assumption
    volume_anomaly = n_articles / typical_weekly

    # Composite score (0-100)
    normalized = (avg_sentiment + 1) / 2  # map [-1, 1] to [0, 1]
    composite = normalized * 100

    if composite > 65:
        label = "Positive"
    elif composite > 45:
        label = "Neutral"
    else:
        label = "Negative"

    return {
        "ticker": ticker,
        "sentiment_score": round(composite, 1),
        "sentiment_label": label,
        "avg_sentiment": round(avg_sentiment, 4),
        "recent_sentiment": round(recent_avg, 4),
        "sentiment_momentum": round(momentum, 4),
        "momentum_label": "Improving" if momentum > 0.1 else "Deteriorating" if momentum < -0.1 else "Stable",
        "news_volume": n_articles,
        "volume_anomaly": round(volume_anomaly, 2),
        "volume_label": "High" if volume_anomaly > 2 else "Normal" if volume_anomaly > 0.5 else "Low",
    }


def _keyword_sentiment(headline: str) -> float:
    """Simple keyword-based sentiment scoring."""
    positive = {"beat", "surge", "jump", "rally", "upgrade", "buy", "bullish",
                "growth", "profit", "record", "strong", "outperform", "raise"}
    negative = {"miss", "fall", "drop", "decline", "downgrade", "sell", "bearish",
                "loss", "weak", "cut", "layoff", "warning", "crash", "plunge"}

    words = set(headline.lower().split())
    pos_count = len(words & positive)
    neg_count = len(words & negative)
    total = pos_count + neg_count

    if total == 0:
        return 0.0
    return (pos_count - neg_count) / total


def _demo_sentiment(ticker: str) -> dict:
    """Demo sentiment data."""
    rng = np.random.default_rng(seed=hash(ticker) % 2**32)
    score = float(rng.uniform(35, 75))
    return {
        "ticker": ticker,
        "sentiment_score": round(score, 1),
        "sentiment_label": "Positive" if score > 60 else "Neutral" if score > 40 else "Negative",
        "avg_sentiment": round((score / 100 * 2) - 1, 4),
        "recent_sentiment": round((score / 100 * 2) - 1 + rng.uniform(-0.1, 0.1), 4),
        "sentiment_momentum": round(float(rng.uniform(-0.2, 0.2)), 4),
        "momentum_label": "Stable",
        "news_volume": int(rng.integers(5, 25)),
        "volume_anomaly": round(float(rng.uniform(0.5, 2.0)), 2),
        "volume_label": "Normal",
    }
