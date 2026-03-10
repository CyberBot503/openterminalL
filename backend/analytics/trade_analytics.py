"""AI Performance Analytics for Trading Journal.

Analyses a list of closed trades to compute win/loss patterns, timing
efficiency, risk management scoring, behavioral diagnostics, and an
overall performance grade.

Ultra-tier analytics module for OpenTerminal.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

import numpy as np


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

_MINIMUM_TRADES = 5  # Minimum trades for meaningful analysis


def _parse_timestamp(ts: str | datetime | float | int | None) -> Optional[datetime]:
    """Best-effort parse of a timestamp into a timezone-aware datetime."""
    if ts is None:
        return None
    if isinstance(ts, datetime):
        if ts.tzinfo is None:
            return ts.replace(tzinfo=timezone.utc)
        return ts
    if isinstance(ts, (int, float)):
        try:
            return datetime.fromtimestamp(ts, tz=timezone.utc)
        except (OSError, ValueError, OverflowError):
            return None
    if isinstance(ts, str):
        # Try common ISO formats
        for fmt in (
            "%Y-%m-%dT%H:%M:%S%z",
            "%Y-%m-%dT%H:%M:%S.%f%z",
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%dT%H:%M:%S.%f",
            "%Y-%m-%d %H:%M:%S%z",
            "%Y-%m-%d %H:%M:%S.%f%z",
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d %H:%M:%S.%f",
            "%Y-%m-%d",
        ):
            try:
                dt = datetime.strptime(ts, fmt)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                return dt
            except ValueError:
                continue
    return None


def _hold_time_hours(opened: Optional[datetime], closed: Optional[datetime]) -> Optional[float]:
    """Compute hold time in hours between two datetimes."""
    if opened is None or closed is None:
        return None
    delta = closed - opened
    total_seconds = delta.total_seconds()
    if total_seconds < 0:
        return None
    return total_seconds / 3600.0


def _consecutive_streaks(outcomes: list[bool]) -> tuple[int, int]:
    """Compute max consecutive True streak and max consecutive False streak."""
    if not outcomes:
        return 0, 0

    max_win_streak = 0
    max_loss_streak = 0
    current_streak = 0
    current_is_win = outcomes[0]

    for outcome in outcomes:
        if outcome == current_is_win:
            current_streak += 1
        else:
            current_is_win = outcome
            current_streak = 1

        if current_is_win:
            max_win_streak = max(max_win_streak, current_streak)
        else:
            max_loss_streak = max(max_loss_streak, current_streak)

    return max_win_streak, max_loss_streak


def _compute_max_drawdown(pnl_sequence: list[float]) -> float:
    """Compute max drawdown percentage from a sequential PnL series.

    Treats the PnL series as cumulative equity changes and finds the
    largest peak-to-trough decline as a percentage of the peak.
    """
    if len(pnl_sequence) < 2:
        return 0.0

    # Build cumulative equity curve (starting at an arbitrary base of 10000)
    base = 10000.0
    equity = [base]
    for pnl in pnl_sequence:
        equity.append(equity[-1] + pnl)

    equity_arr = np.array(equity, dtype=np.float64)

    # Ensure no zero/negative equity for percentage calc
    if np.any(equity_arr <= 0):
        # Shift everything up so minimum equity is positive
        shift = abs(np.min(equity_arr)) + 1.0
        equity_arr += shift

    peak = equity_arr[0]
    max_dd = 0.0

    for val in equity_arr[1:]:
        if val > peak:
            peak = val
        dd = (peak - val) / peak
        if dd > max_dd:
            max_dd = dd

    return round(max_dd * 100.0, 4)  # as percentage


def _risk_consistency_score(values: np.ndarray) -> float:
    """0-1 score where 1 means very consistent (low relative std).

    Uses coefficient of variation (CV).  Lower CV => higher score.
    """
    if len(values) < 2:
        return 1.0
    mean_val = np.mean(np.abs(values))
    if mean_val == 0:
        return 1.0
    cv = float(np.std(values) / mean_val)
    # Map CV to 0-1: CV of 0 => 1.0, CV of 2+ => ~0.0
    score = max(0.0, 1.0 - cv / 2.0)
    return round(score, 4)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def analyze_trade_performance(trades: list[dict]) -> dict:
    """Analyze closed trade performance.

    Parameters
    ----------
    trades : list[dict]
        Each dict should contain at minimum:
            - pnl (float): profit/loss in dollar terms
            - pnl_pct (float): profit/loss as a percentage
        Optional but recommended fields:
            - ticker (str)
            - side (str): "long" / "short"
            - quantity (float)
            - entry_price (float)
            - exit_price (float)
            - opened_at (str/datetime/float): trade open timestamp
            - closed_at (str/datetime/float): trade close timestamp
            - trade_type (str)

    Returns
    -------
    dict
        Comprehensive performance analytics.  See module docstring for schema.
    """
    if not trades:
        return _empty_result("No trades provided.")

    # ------------------------------------------------------------------
    # Parse and validate trades
    # ------------------------------------------------------------------
    valid_trades: list[dict] = []
    for t in trades:
        pnl = t.get("pnl")
        pnl_pct = t.get("pnl_pct")
        if pnl is None and pnl_pct is None:
            continue  # skip trades with no PnL data
        trade = {
            "ticker": t.get("ticker", "UNKNOWN"),
            "side": t.get("side", "unknown"),
            "quantity": float(t.get("quantity", 0)),
            "entry_price": float(t.get("entry_price", 0)),
            "exit_price": float(t.get("exit_price", 0)),
            "pnl": float(pnl) if pnl is not None else 0.0,
            "pnl_pct": float(pnl_pct) if pnl_pct is not None else 0.0,
            "opened_at": _parse_timestamp(t.get("opened_at")),
            "closed_at": _parse_timestamp(t.get("closed_at")),
            "trade_type": t.get("trade_type", "unknown"),
        }
        valid_trades.append(trade)

    total_trades = len(valid_trades)
    if total_trades == 0:
        return _empty_result("No valid trades with PnL data.")

    # ------------------------------------------------------------------
    # 1. Win/Loss pattern analysis
    # ------------------------------------------------------------------
    wins = [t for t in valid_trades if t["pnl"] > 0]
    losses = [t for t in valid_trades if t["pnl"] < 0]
    breakevens = [t for t in valid_trades if t["pnl"] == 0]

    win_count = len(wins)
    loss_count = len(losses)
    win_rate = round(win_count / total_trades, 4) if total_trades > 0 else 0.0

    avg_win_pct = round(float(np.mean([t["pnl_pct"] for t in wins])), 4) if wins else 0.0
    avg_loss_pct = round(float(np.mean([t["pnl_pct"] for t in losses])), 4) if losses else 0.0

    gross_wins = sum(t["pnl"] for t in wins)
    gross_losses = abs(sum(t["pnl"] for t in losses))

    if gross_losses > 0:
        profit_factor = round(gross_wins / gross_losses, 4)
    elif gross_wins > 0:
        profit_factor = float("inf")
    else:
        profit_factor = 0.0

    # Expectancy = (win_rate * avg_win) - (loss_rate * avg_loss)
    loss_rate = 1.0 - win_rate
    avg_win_abs = float(np.mean([abs(t["pnl_pct"]) for t in wins])) if wins else 0.0
    avg_loss_abs = float(np.mean([abs(t["pnl_pct"]) for t in losses])) if losses else 0.0
    expectancy = round(win_rate * avg_win_abs - loss_rate * avg_loss_abs, 4)

    # Consecutive streaks
    outcomes = [t["pnl"] > 0 for t in valid_trades]
    max_consecutive_wins, max_consecutive_losses = _consecutive_streaks(outcomes)

    # ------------------------------------------------------------------
    # 2. Timing efficiency
    # ------------------------------------------------------------------
    winner_hold_times: list[float] = []
    loser_hold_times: list[float] = []

    for t in valid_trades:
        ht = _hold_time_hours(t["opened_at"], t["closed_at"])
        if ht is not None:
            if t["pnl"] > 0:
                winner_hold_times.append(ht)
            elif t["pnl"] < 0:
                loser_hold_times.append(ht)

    avg_hold_winners = round(float(np.mean(winner_hold_times)), 2) if winner_hold_times else 0.0
    avg_hold_losers = round(float(np.mean(loser_hold_times)), 2) if loser_hold_times else 0.0

    # Timing grade
    if avg_hold_winners > 0 and avg_hold_losers > 0:
        hold_ratio = avg_hold_losers / avg_hold_winners
        if hold_ratio > 2.0:
            timing_grade = "Poor"  # Holding losers way too long
        elif hold_ratio > 1.3:
            timing_grade = "Needs Improvement"
        else:
            timing_grade = "Good"
    elif winner_hold_times or loser_hold_times:
        timing_grade = "Needs Improvement"  # Insufficient data for one side
    else:
        timing_grade = "Good"  # No timing data — default to neutral

    # ------------------------------------------------------------------
    # 3. Risk management scoring
    # ------------------------------------------------------------------
    pnl_sequence = [t["pnl"] for t in valid_trades]
    max_drawdown_pct = _compute_max_drawdown(pnl_sequence)

    # PnL percentage consistency
    pnl_pct_arr = np.array([t["pnl_pct"] for t in valid_trades], dtype=np.float64)
    risk_consistency = _risk_consistency_score(pnl_pct_arr)

    # Position sizing consistency
    position_sizes = np.array(
        [t["quantity"] * t["entry_price"] for t in valid_trades if t["entry_price"] > 0],
        dtype=np.float64,
    )
    sizing_consistency = _risk_consistency_score(position_sizes) if len(position_sizes) >= 2 else 1.0

    # Largest single loss as % of peak equity
    if losses:
        largest_loss = max(abs(t["pnl"]) for t in losses)
        equity_base = 10000.0 + max(0, sum(pnl_sequence))
        largest_loss_pct = round(largest_loss / equity_base * 100.0, 4) if equity_base > 0 else 0.0
    else:
        largest_loss_pct = 0.0

    # ------------------------------------------------------------------
    # 4. Behavioral diagnostics
    # ------------------------------------------------------------------
    behavioral_flags: list[str] = []

    if total_trades >= _MINIMUM_TRADES:
        # Revenge trading: loss followed by immediately larger position
        revenge_count = 0
        for i in range(1, len(valid_trades)):
            prev = valid_trades[i - 1]
            curr = valid_trades[i]
            if prev["pnl"] < 0:
                prev_size = prev["quantity"] * prev["entry_price"]
                curr_size = curr["quantity"] * curr["entry_price"]
                if prev_size > 0 and curr_size > 1.5 * prev_size:
                    revenge_count += 1
        if revenge_count >= 2:
            behavioral_flags.append(
                f"Revenge trading detected ({revenge_count} instances): "
                "increasing position size after losses"
            )

        # Fear of losing: wins followed by smaller positions
        fear_count = 0
        for i in range(1, len(valid_trades)):
            prev = valid_trades[i - 1]
            curr = valid_trades[i]
            if prev["pnl"] > 0:
                prev_size = prev["quantity"] * prev["entry_price"]
                curr_size = curr["quantity"] * curr["entry_price"]
                if prev_size > 0 and curr_size < 0.5 * prev_size:
                    fear_count += 1
        if fear_count >= 2:
            behavioral_flags.append(
                f"Fear of losing detected ({fear_count} instances): "
                "reducing position size after wins"
            )

        # Overconfidence: win streak (3+) followed by outsized position that loses
        streak = 0
        for i in range(len(valid_trades)):
            if valid_trades[i]["pnl"] > 0:
                streak += 1
            else:
                if streak >= 3 and i < len(valid_trades):
                    curr_size = valid_trades[i]["quantity"] * valid_trades[i]["entry_price"]
                    # Compare to average position size
                    if len(position_sizes) > 0:
                        avg_size = float(np.mean(position_sizes))
                        if avg_size > 0 and curr_size > 1.5 * avg_size:
                            behavioral_flags.append(
                                "Overconfidence detected: outsized losing position "
                                f"after {streak}-win streak"
                            )
                            break
                streak = 0

        # Holding losers too long
        if timing_grade == "Poor":
            behavioral_flags.append(
                f"Holding losers too long: avg loser hold ({avg_hold_losers:.1f}h) "
                f"> 2x avg winner hold ({avg_hold_winners:.1f}h)"
            )

        # Inconsistent position sizing
        if sizing_consistency < 0.4:
            behavioral_flags.append(
                "Inconsistent position sizing: consider standardizing trade sizes"
            )

    if not behavioral_flags:
        behavioral_flags.append("No significant behavioral issues detected")

    # ------------------------------------------------------------------
    # 5. Performance grade
    # ------------------------------------------------------------------
    grade_score = 0.0

    # Win rate contribution (0-25 points)
    grade_score += min(25.0, win_rate * 40.0)

    # Profit factor contribution (0-25 points)
    pf_capped = min(profit_factor, 3.0) if profit_factor != float("inf") else 3.0
    grade_score += (pf_capped / 3.0) * 25.0

    # Risk management (0-25 points)
    if max_drawdown_pct < 5:
        grade_score += 25.0
    elif max_drawdown_pct < 10:
        grade_score += 20.0
    elif max_drawdown_pct < 20:
        grade_score += 12.0
    elif max_drawdown_pct < 30:
        grade_score += 5.0

    # Consistency & timing (0-25 points)
    grade_score += risk_consistency * 12.5
    if timing_grade == "Good":
        grade_score += 12.5
    elif timing_grade == "Needs Improvement":
        grade_score += 6.0

    if grade_score >= 85:
        performance_grade = "A"
    elif grade_score >= 70:
        performance_grade = "B"
    elif grade_score >= 55:
        performance_grade = "C"
    elif grade_score >= 40:
        performance_grade = "D"
    else:
        performance_grade = "F"

    # Downgrade if insufficient data
    if total_trades < _MINIMUM_TRADES:
        performance_grade = performance_grade + "*"  # asterisk = low confidence

    # ------------------------------------------------------------------
    # 6. Recommendations
    # ------------------------------------------------------------------
    recommendations: list[str] = []

    if win_rate < 0.4:
        recommendations.append(
            "Win rate is below 40%. Review entry criteria and consider "
            "using tighter entry filters."
        )
    if profit_factor < 1.0 and profit_factor > 0:
        recommendations.append(
            "Profit factor is below 1.0 (losing money overall). "
            "Focus on cutting losses faster or improving win selection."
        )
    if avg_loss_abs > avg_win_abs * 1.5 and avg_win_abs > 0:
        recommendations.append(
            "Average loss exceeds average win by 50%+. Consider using "
            "stop-losses to limit downside per trade."
        )
    if timing_grade == "Poor":
        recommendations.append(
            "Losers are held significantly longer than winners. "
            "Set time-based stop rules to exit losing trades earlier."
        )
    if max_drawdown_pct > 20:
        recommendations.append(
            f"Max drawdown is {max_drawdown_pct:.1f}%. Reduce position sizes "
            "or implement portfolio-level risk limits."
        )
    if sizing_consistency < 0.4:
        recommendations.append(
            "Position sizing is highly inconsistent. Use a fixed percentage "
            "of equity per trade for more predictable outcomes."
        )
    if expectancy < 0:
        recommendations.append(
            "Negative expectancy indicates the current strategy loses money "
            "on average per trade. Consider paper trading until the strategy "
            "is refined."
        )

    if not recommendations:
        recommendations.append(
            "Performance metrics look solid. Continue monitoring and "
            "maintain trading discipline."
        )

    return {
        "total_trades": total_trades,
        "win_rate": win_rate,
        "profit_factor": profit_factor,
        "expectancy": expectancy,
        "avg_win_pct": avg_win_pct,
        "avg_loss_pct": avg_loss_pct,
        "max_consecutive_wins": max_consecutive_wins,
        "max_consecutive_losses": max_consecutive_losses,
        "avg_hold_winners": avg_hold_winners,
        "avg_hold_losers": avg_hold_losers,
        "timing_grade": timing_grade,
        "max_drawdown_pct": max_drawdown_pct,
        "risk_consistency": risk_consistency,
        "behavioral_flags": behavioral_flags,
        "performance_grade": performance_grade,
        "recommendations": recommendations,
    }


def _empty_result(reason: str = "No data") -> dict:
    """Return a default result for degenerate inputs."""
    return {
        "total_trades": 0,
        "win_rate": 0.0,
        "profit_factor": 0.0,
        "expectancy": 0.0,
        "avg_win_pct": 0.0,
        "avg_loss_pct": 0.0,
        "max_consecutive_wins": 0,
        "max_consecutive_losses": 0,
        "avg_hold_winners": 0.0,
        "avg_hold_losers": 0.0,
        "timing_grade": "Good",
        "max_drawdown_pct": 0.0,
        "risk_consistency": 1.0,
        "behavioral_flags": [reason],
        "performance_grade": "F",
        "recommendations": ["Insufficient trade history for analysis."],
    }
