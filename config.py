"""
config.py — load all settings from environment variables
Copy .env.example → .env and fill in your values.
"""
import os
from dotenv import load_dotenv

load_dotenv()

# ── Telegram ────────────────────────────────────────────────────
BOT_TOKEN: str = os.environ["TELEGRAM_BOT_TOKEN"]

# ── Notion ──────────────────────────────────────────────────────
NOTION_TOKEN: str = os.environ["NOTION_TOKEN"]

# Database IDs (copy from Notion URL after creating each DB)
NOTION_DB_PRICES: str     = os.environ["NOTION_DB_PRICES"]      # Gold Prices DB
NOTION_DB_TRADES: str     = os.environ["NOTION_DB_TRADES"]      # Trades DB
NOTION_DB_PORTFOLIO: str  = os.environ["NOTION_DB_PORTFOLIO"]   # Portfolio DB
NOTION_DB_ALERTS: str     = os.environ["NOTION_DB_ALERTS"]      # Price Alerts DB

# ── Price fetch ─────────────────────────────────────────────────
PRICE_FETCH_INTERVAL_MIN: int = int(os.getenv("PRICE_FETCH_INTERVAL_MIN", "30"))

# ── Gold types ──────────────────────────────────────────────────
GOLD_TYPES = {
    "sjc":  "SJC",
    "9999": "9999",
    "nhan": "9999",   # alias
}

# Default fee per transaction (VNĐ)
DEFAULT_FEE: int = int(os.getenv("DEFAULT_FEE", "50000"))
