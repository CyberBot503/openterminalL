"""
Ultra Layer — Deterministic Research Pipeline.

Provides versioned analysis snapshots, change detection between runs,
and a systematic research checklist with completion tracking.
"""

import hashlib
import json
from datetime import datetime, timezone

import numpy as np


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_json_serializable(obj):
    """Recursively convert numpy types so *json.dumps* succeeds."""
    if isinstance(obj, dict):
        return {k: _make_json_serializable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_make_json_serializable(i) for i in obj]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        return float(obj)
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    return obj


def _snapshot_hash(data: dict) -> str:
    """Return the first 8 hex characters of the MD5 of *data*'s JSON repr."""
    serializable = _make_json_serializable(data)
    raw = json.dumps(serializable, sort_keys=True, default=str).encode("utf-8")
    return hashlib.md5(raw).hexdigest()[:8]


# ---------------------------------------------------------------------------
# Checklist definitions
# ---------------------------------------------------------------------------

_CHECKLIST_ITEMS = [
    {
        "name": "Fundamental Analysis",
        "key_paths": ["des_data", "fundamental", "fundamentals"],
        "details_present": "DES / fundamental data available",
        "details_missing": "Missing fundamental data — run 'des <ticker>' to fetch",
        "command_hint": "des",
    },
    {
        "name": "Technical Analysis",
        "key_paths": ["patterns", "technical", "technical_patterns"],
        "details_present": "Technical patterns detected",
        "details_missing": "No technical pattern data — run 'ta <ticker>' or ensure pattern detection ran",
        "command_hint": "ta",
    },
    {
        "name": "Quantitative / ML Models",
        "key_paths": ["ml_meta_model", "ml_model", "quantitative"],
        "details_present": "ML meta-model results present",
        "details_missing": "Missing ML model results — run full analysis pipeline",
        "command_hint": "analyze",
    },
    {
        "name": "Risk Assessment",
        "key_paths": ["stress_test", "evt", "risk"],
        "details_present": "Stress test and/or EVT results present",
        "details_missing": "Missing risk layer — run stress-test / EVT modules",
        "command_hint": "risk",
    },
    {
        "name": "Sentiment / Insider Activity",
        "key_paths": ["insider", "sentiment", "insider_activity"],
        "details_present": "Insider / sentiment data available",
        "details_missing": "No insider or sentiment data — run sentiment scan",
        "command_hint": "sentiment",
    },
]


def _evaluate_checklist(current_analysis: dict) -> list[dict]:
    """
    Walk through the research checklist and mark each item as
    ``"complete"`` or ``"incomplete"`` depending on whether the relevant
    keys exist (and are non-empty) in *current_analysis*.
    """
    results: list[dict] = []
    for item in _CHECKLIST_ITEMS:
        found = False
        for key in item["key_paths"]:
            value = current_analysis.get(key)
            if value is not None and value != {} and value != []:
                found = True
                break
        results.append(
            {
                "name": item["name"],
                "status": "complete" if found else "incomplete",
                "details": item["details_present"] if found else item["details_missing"],
            }
        )
    return results


def _completeness_score(checklist: list[dict]) -> float:
    """Percentage of checklist items that are complete (0-100)."""
    if not checklist:
        return 0.0
    complete = sum(1 for c in checklist if c["status"] == "complete")
    return round(100.0 * complete / len(checklist), 2)


# ---------------------------------------------------------------------------
# Diff engine
# ---------------------------------------------------------------------------

_DIFF_METRIC_KEYS = [
    # (layer_name, path_in_analysis, metric_keys_to_compare)
    ("fundamental", "des_data", ["pe_ratio", "market_cap", "revenue", "eps"]),
    ("fundamental", "fundamental", ["pe_ratio", "market_cap", "revenue", "eps"]),
    ("technical", "patterns", ["pattern_count", "signal_strength"]),
    ("technical", "technical", ["pattern_count", "signal_strength"]),
    ("ml_model", "ml_meta_model", ["prediction", "confidence", "accuracy"]),
    ("ml_model", "ml_model", ["prediction", "confidence", "accuracy"]),
    ("risk", "stress_test", ["max_drawdown", "var_95", "cvar_95"]),
    ("risk", "evt", ["var_99", "es_99"]),
    ("sentiment", "insider", ["net_insider_score", "insider_signal"]),
    ("sentiment", "sentiment", ["score", "signal"]),
]

SIGNIFICANT_CHANGE_THRESHOLD = 0.10  # 10%


def _safe_numeric(value):
    """Try to cast *value* to float; return None on failure."""
    if value is None:
        return None
    try:
        v = float(value)
        return v if not np.isnan(v) else None
    except (TypeError, ValueError):
        return None


def _compute_diff(current: dict, previous: dict) -> dict:
    """
    Compare *current* and *previous* analysis dicts.

    Returns a diff dict with:
    - changed_layers: list of layer names that changed >10%
    - improvements: list of description strings
    - deteriorations: list of description strings
    - new_flags / resolved_flags: flags present in one but not the other
    - summary: human-readable summary string
    """
    changed_layers: list[str] = []
    improvements: list[str] = []
    deteriorations: list[str] = []
    seen_layers: set[str] = set()

    for layer_name, path, metrics in _DIFF_METRIC_KEYS:
        cur_section = current.get(path)
        prev_section = previous.get(path)
        if cur_section is None or prev_section is None:
            continue
        if not isinstance(cur_section, dict) or not isinstance(prev_section, dict):
            continue

        for metric in metrics:
            cur_val = _safe_numeric(cur_section.get(metric))
            prev_val = _safe_numeric(prev_section.get(metric))
            if cur_val is None or prev_val is None:
                continue

            # Percentage change (relative to previous)
            if prev_val == 0:
                if cur_val == 0:
                    continue
                pct_change = 1.0  # treat 0 -> non-zero as 100% change
            else:
                pct_change = abs(cur_val - prev_val) / abs(prev_val)

            if pct_change >= SIGNIFICANT_CHANGE_THRESHOLD:
                if layer_name not in seen_layers:
                    changed_layers.append(layer_name)
                    seen_layers.add(layer_name)

                direction = "increased" if cur_val > prev_val else "decreased"
                description = (
                    f"{layer_name}.{metric} {direction} by "
                    f"{pct_change * 100:.1f}% "
                    f"({prev_val:.4g} -> {cur_val:.4g})"
                )

                # Heuristic: for risk metrics (drawdown, var) an increase is
                # a deterioration; for confidence/accuracy an increase is an
                # improvement.
                risk_metrics = {"max_drawdown", "var_95", "cvar_95", "var_99", "es_99"}
                if metric in risk_metrics:
                    if cur_val > prev_val:
                        deteriorations.append(description)
                    else:
                        improvements.append(description)
                else:
                    if cur_val > prev_val:
                        improvements.append(description)
                    else:
                        deteriorations.append(description)

    # --- Flag diff ---
    cur_flags = set(_extract_flags(current))
    prev_flags = set(_extract_flags(previous))
    new_flags = sorted(cur_flags - prev_flags)
    resolved_flags = sorted(prev_flags - cur_flags)

    # --- Summary ---
    parts: list[str] = []
    if changed_layers:
        parts.append(f"{len(changed_layers)} layer(s) changed significantly: {', '.join(changed_layers)}")
    if improvements:
        parts.append(f"{len(improvements)} improvement(s)")
    if deteriorations:
        parts.append(f"{len(deteriorations)} deterioration(s)")
    if new_flags:
        parts.append(f"{len(new_flags)} new flag(s)")
    if resolved_flags:
        parts.append(f"{len(resolved_flags)} resolved flag(s)")
    summary = "; ".join(parts) if parts else "No significant changes detected"

    return {
        "changed_layers": changed_layers,
        "improvements": improvements,
        "deteriorations": deteriorations,
        "new_flags": new_flags,
        "resolved_flags": resolved_flags,
        "summary": summary,
    }


def _extract_flags(analysis: dict) -> list[str]:
    """
    Pull out any flag-like entries from a flat or nested analysis dict.
    Looks for keys ending with ``_flag`` or ``_signal`` whose values are
    truthy strings or booleans.
    """
    flags: list[str] = []
    for key, value in analysis.items():
        if isinstance(value, dict):
            for sub_key, sub_val in value.items():
                if sub_key.endswith(("_flag", "_signal")) and sub_val:
                    flags.append(f"{key}.{sub_key}={sub_val}")
        elif key.endswith(("_flag", "_signal")) and value:
            flags.append(f"{key}={value}")
    return flags


# ---------------------------------------------------------------------------
# Recommendation engine
# ---------------------------------------------------------------------------

def _build_recommendation(checklist: list[dict], completeness: float) -> str:
    """Generate a recommendation string based on missing checklist items."""
    if completeness >= 100.0:
        return "Analysis complete — all research layers present"

    missing_names: list[str] = []
    missing_commands: list[str] = []
    for item_def, item_result in zip(_CHECKLIST_ITEMS, checklist):
        if item_result["status"] == "incomplete":
            missing_names.append(item_result["name"])
            missing_commands.append(item_def["command_hint"])

    command_str = ", ".join(f"'{c}'" for c in missing_commands)
    name_str = ", ".join(missing_names)
    return (
        f"Missing {name_str} — recommend running {command_str} "
        f"to reach full coverage ({completeness:.0f}% complete)"
    )


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def run_research_pipeline(
    ticker: str,
    current_analysis: dict,
    previous_snapshot: dict | None = None,
) -> dict:
    """
    Execute the deterministic research pipeline for *ticker*.

    Parameters
    ----------
    ticker : str
        Asset ticker symbol.
    current_analysis : dict
        The full analysis result dict produced by the orchestration layer.
    previous_snapshot : dict, optional
        A previously saved snapshot (as returned by this function) to
        enable change-detection / diff.

    Returns
    -------
    dict
        Pipeline results including version, hash, checklist, completeness,
        optional diff, and recommendation.
    """
    # --- Versioning ---
    version = datetime.now(timezone.utc).isoformat()
    snapshot_hash = _snapshot_hash(current_analysis)

    # --- Checklist ---
    checklist = _evaluate_checklist(current_analysis)
    completeness = _completeness_score(checklist)

    # --- Recommendation ---
    recommendation = _build_recommendation(checklist, completeness)

    result: dict = {
        "ticker": ticker,
        "version": version,
        "snapshot_hash": snapshot_hash,
        "checklist": checklist,
        "completeness_score": completeness,
        "recommendation": recommendation,
    }

    # --- Diff (if previous snapshot available) ---
    if previous_snapshot is not None:
        prev_analysis = previous_snapshot.get("_analysis", previous_snapshot)
        diff = _compute_diff(current_analysis, prev_analysis)
        result["diff"] = diff

    # Embed a copy of the analysis for future diffing
    result["_analysis"] = _make_json_serializable(current_analysis)

    return result
