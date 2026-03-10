"""Application configuration."""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_BUILD = BASE_DIR.parent / "frontend" / "dist"
DB_PATH = BASE_DIR / "db" / "openterminal.db"

# Server
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "8000"))

# OpenBB provider API keys (set in .env or Replit secrets)
OBB_KEYS = {
    "fmp": os.getenv("FMP_API_KEY", ""),
    "polygon": os.getenv("POLYGON_API_KEY", ""),
    "tiingo": os.getenv("TIINGO_API_KEY", ""),
    "alpha_vantage": os.getenv("ALPHA_VANTAGE_API_KEY", ""),
    "benzinga": os.getenv("BENZINGA_API_KEY", ""),
    "intrinio": os.getenv("INTRINIO_API_KEY", ""),
    "tradier": os.getenv("TRADIER_API_KEY", ""),
}

# AI Analysts — Groq (Alpha: DeepSeek, Beta: Qwen)
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_BASE_URL = os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1")
ALPHA_MODEL = os.getenv("ALPHA_MODEL", "llama-3.3-70b-versatile")
BETA_MODEL = os.getenv("BETA_MODEL", "qwen/qwen3-32b")

# AI Gamma — Google Gemini (Senior Reviewer)
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

# Finnhub
FINNHUB_API_KEY = os.getenv("FINNHUB_API_KEY", "")

# SEC EDGAR
SEC_EDGAR_USER_AGENT = os.getenv("SEC_EDGAR_USER_AGENT", "OpenTerminal/4.0 (openterminal@example.com)")

# Analysis cache
ANALYSIS_CACHE_TTL_MINUTES = int(os.getenv("ANALYSIS_CACHE_TTL", "30"))

# Trading
TRADING_STARTING_BALANCE = float(os.getenv("TRADING_STARTING_BALANCE", "100000"))
