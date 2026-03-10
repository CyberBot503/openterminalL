"""
K-Nearest Neighbors peer valuation.

Finds the most similar companies based on fundamental metrics
and computes relative valuation z-scores.
"""

from __future__ import annotations

import numpy as np


def find_peers_knn(
    target: dict,
    universe: list[dict],
    features: list[str] | None = None,
    k: int = 10,
) -> list[dict]:
    """
    Find K most similar companies using KNN on fundamental features.

    Args:
        target: Dict of fundamental metrics for the target company.
        universe: List of dicts for the comparison universe.
        features: Metric names to use for similarity (default: common valuation metrics).
        k: Number of nearest neighbors.

    Returns:
        List of peer dicts with similarity scores and z-scores.
    """
    if features is None:
        features = [
            "pe_ratio", "price_to_book", "ev_to_ebitda",
            "profit_margin", "return_on_equity", "revenue_growth",
            "debt_to_equity", "market_cap",
        ]

    try:
        from sklearn.neighbors import NearestNeighbors
        from sklearn.preprocessing import StandardScaler
        return _sklearn_knn(target, universe, features, k)
    except ImportError:
        return _manual_knn(target, universe, features, k)


def _sklearn_knn(target, universe, features, k):
    """KNN using scikit-learn."""
    from sklearn.neighbors import NearestNeighbors
    from sklearn.preprocessing import StandardScaler

    # Build feature matrix
    valid_companies = []
    feature_matrix = []

    for company in universe:
        row = []
        valid = True
        for f in features:
            val = company.get(f)
            if val is None or not isinstance(val, (int, float)):
                valid = False
                break
            row.append(float(val))
        if valid:
            valid_companies.append(company)
            feature_matrix.append(row)

    if not feature_matrix:
        return []

    # Target feature vector
    target_row = []
    for f in features:
        val = target.get(f)
        if val is None:
            val = 0
        target_row.append(float(val))

    X = np.array(feature_matrix)
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    target_scaled = scaler.transform([target_row])

    k_actual = min(k, len(valid_companies))
    knn = NearestNeighbors(n_neighbors=k_actual, metric="euclidean")
    knn.fit(X_scaled)

    distances, indices = knn.kneighbors(target_scaled)

    # Compute z-scores for each peer
    means = np.mean(X_scaled, axis=0)
    stds = np.std(X_scaled, axis=0)

    peers = []
    for dist, idx in zip(distances[0], indices[0]):
        company = valid_companies[idx].copy()
        company["similarity_distance"] = round(float(dist), 4)
        company["z_scores"] = {
            features[j]: round(float((X_scaled[idx][j] - means[j]) / stds[j]) if stds[j] > 0 else 0, 3)
            for j in range(len(features))
        }
        peers.append(company)

    return peers


def _manual_knn(target, universe, features, k):
    """Fallback KNN without sklearn."""
    # Compute values and normalize manually
    valid = []
    for company in universe:
        row = {}
        ok = True
        for f in features:
            val = company.get(f)
            if val is None or not isinstance(val, (int, float)):
                ok = False
                break
            row[f] = float(val)
        if ok:
            valid.append((company, row))

    if not valid:
        return []

    # Compute mean and std for normalization
    stats = {}
    for f in features:
        vals = [r[f] for _, r in valid]
        stats[f] = {"mean": np.mean(vals), "std": np.std(vals) or 1.0}

    # Normalize target
    target_norm = {}
    for f in features:
        val = float(target.get(f, 0))
        target_norm[f] = (val - stats[f]["mean"]) / stats[f]["std"]

    # Compute distances
    scored = []
    for company, row in valid:
        dist = 0
        for f in features:
            norm_val = (row[f] - stats[f]["mean"]) / stats[f]["std"]
            dist += (norm_val - target_norm[f]) ** 2
        dist = np.sqrt(dist)
        company_copy = company.copy()
        company_copy["similarity_distance"] = round(float(dist), 4)
        scored.append(company_copy)

    scored.sort(key=lambda x: x["similarity_distance"])
    return scored[:k]
