"""
Command Registry — The <GO> Dispatcher.

Parses Bloomberg-style commands like "AAPL DES <GO>" and routes them
to the appropriate handler. Supports asset class context via yellow keys
(EQUITY, GOVT, CORP, CMDTY, INDEX, CURNCY, MTGE, MUNI, PFD, M-MKT).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable, Awaitable

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter()

# ---------------------------------------------------------------------------
# Types
# ---------------------------------------------------------------------------

CommandHandler = Callable[["ParsedCommand"], Awaitable[dict[str, Any]]]


@dataclass
class ParsedCommand:
    raw: str
    command: str
    ticker: str | None = None
    asset_class: str | None = None
    args: list[str] = field(default_factory=list)
    tier: str = "STANDARD"


class CommandRequest(BaseModel):
    input: str  # e.g. "AAPL DES" or "EQS" or "AAPL US EQUITY GP"
    tier: str = "STANDARD"  # STANDARD, PRO, or ULTRA


class CommandResponse(BaseModel):
    command: str
    ticker: str | None = None
    asset_class: str | None = None
    view: str  # which frontend component to render
    data: Any = None
    error: str | None = None
    tier: str = "STANDARD"


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------

ASSET_CLASSES = {
    "EQUITY", "GOVT", "CORP", "CMDTY", "INDEX",
    "CURNCY", "MTGE", "MUNI", "PFD", "M-MKT",
}

COMMANDS: dict[str, tuple[CommandHandler, str]] = {}
# Maps command name -> (handler_func, frontend_view_name)


def register(name: str, view: str):
    """Decorator to register a command handler."""
    def decorator(func: CommandHandler):
        COMMANDS[name.upper()] = (func, view)
        return func
    return decorator


def parse(raw: str) -> ParsedCommand:
    """
    Parse Bloomberg-style input.

    Examples:
        "AAPL DES"           -> ticker=AAPL, command=DES
        "AAPL US EQUITY DES" -> ticker=AAPL, asset_class=EQUITY, command=DES
        "EQS"                -> command=EQS (no ticker)
        "GMM"                -> command=GMM (no ticker)
        "DINE"               -> command=DINE (no ticker)
    """
    # Strip <GO> if present and normalize
    cleaned = re.sub(r"<\s*GO\s*>", "", raw, flags=re.IGNORECASE).strip()
    tokens = cleaned.upper().split()

    if not tokens:
        return ParsedCommand(raw=raw, command="")

    # Find the command token (last known command in the token list)
    command = None
    command_idx = -1
    for i, tok in enumerate(tokens):
        if tok in COMMANDS:
            command = tok
            command_idx = i

    if command is None:
        # Maybe the entire input is a ticker — default to DEEP (combined view)
        return ParsedCommand(raw=raw, command="DEEP", ticker=tokens[0])

    # Everything before the command: extract ticker and asset class
    prefix = tokens[:command_idx]
    ticker = None
    asset_class = None
    extra = []

    for tok in prefix:
        if tok in ASSET_CLASSES:
            asset_class = tok
        elif tok == "US" or len(tok) <= 2:
            # Country code like "US", "GB" — skip for now
            extra.append(tok)
        elif ticker is None:
            ticker = tok
        else:
            extra.append(tok)

    # Everything after the command = additional args
    args = tokens[command_idx + 1:]

    return ParsedCommand(
        raw=raw,
        command=command,
        ticker=ticker,
        asset_class=asset_class,
        args=args,
    )


# ---------------------------------------------------------------------------
# API Endpoint
# ---------------------------------------------------------------------------

@router.post("/command", response_model=CommandResponse)
async def execute_command(req: CommandRequest):
    """Execute a Bloomberg-style command."""
    parsed = parse(req.input)
    parsed.tier = req.tier

    if not parsed.command or parsed.command not in COMMANDS:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown command: {parsed.command!r}. Type HELP <GO> for available commands.",
        )

    handler, view = COMMANDS[parsed.command]

    try:
        data = await handler(parsed)
    except Exception as e:
        return CommandResponse(
            command=parsed.command,
            ticker=parsed.ticker,
            asset_class=parsed.asset_class,
            view="error",
            error=str(e),
        )

    # Cache ANALYZE results for COMPARE
    if parsed.command in ("ANALYZE", "DEEP") and parsed.ticker and data and not data.get("error"):
        try:
            from commands.compare import cache_analysis
            # For DEEP, cache the analyze sub-section
            cache_data = data
            if parsed.command == "DEEP" and isinstance(data, dict) and "sections" in data:
                cache_data = data["sections"].get("analyze", data)
            cache_analysis(parsed.ticker, cache_data)
        except ImportError:
            pass

        # Algo bot evaluation (non-blocking)
        try:
            from agent.algo_bot import evaluate_ticker
            eval_data = cache_data if parsed.command == "DEEP" else data
            await evaluate_ticker(parsed.ticker, eval_data)
        except Exception:
            pass

    return CommandResponse(
        command=parsed.command,
        ticker=parsed.ticker,
        asset_class=parsed.asset_class,
        view=view,
        data=data,
        tier=parsed.tier,
    )


@router.get("/commands")
async def list_commands():
    """List all available commands."""
    return {
        name: {"view": view, "requires_ticker": name not in _NO_TICKER_COMMANDS}
        for name, (_, view) in COMMANDS.items()
    }


# Commands that don't require a ticker
_NO_TICKER_COMMANDS = {
    "EQS", "GMM", "IMAP", "SOVM", "DINE", "POSH",
    "BTST", "HELP", "BPS", "BU", "WSL", "COMPARE",
}


# ---------------------------------------------------------------------------
# Import all command modules to trigger @register decorators
# ---------------------------------------------------------------------------
from commands import demo_handlers  # noqa: E402, F401

# Import live data handlers — direct REST API calls to FMP/Polygon/Finnhub/Tiingo.
# These @register over demo_handlers, giving real market data.
from commands import live_data  # noqa: E402, F401

# Import v4.0 command modules (ANALYZE, COMPARE, INSIDER, PATTERN, DEEP)
from commands import analyze, compare, insider, patterns, deep_view  # noqa: E402, F401
