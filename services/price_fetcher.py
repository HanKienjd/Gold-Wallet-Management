"""
services/price_fetcher.py
Scrape live gold prices from SJC and BTMC websites.
"""
from __future__ import annotations
import logging
import re
import httpx
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


def _parse_price(raw: str) -> int:
    """Convert '8.550' or '8,550' or '8550' → 8550 (nghìn đồng/chỉ)."""
    cleaned = re.sub(r"[^\d]", "", raw.strip())
    return int(cleaned) if cleaned else 0


# ── DOJI API Integration ──────────────────────────────────────────

async def fetch_doji() -> dict[str, dict]:
    """
    Fetch raw gold prices from DOJI API.
    Returns: {"SJC": {...}, "9999": {...}}
    """
    url = "http://giavang.doji.vn/api/giavang/?api_key=258fbd2a72ce8481089d88c678e9fe4f"
    result = {}
    try:
        async with httpx.AsyncClient(timeout=10, follow_redirects=True) as client:
            resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
            resp.raise_for_status()
            
        soup = BeautifulSoup(resp.text, "xml")
        
        # SJC equivalent: DOJI HN lẻ
        item = soup.find("Row", attrs={"Key": "dojihanoile"})
        if item:
            buy_luong  = _parse_price(item.get("Buy", "0"))
            sell_luong = _parse_price(item.get("Sell", "0"))
            if buy_luong > 100_000:
                buy_luong //= 10
                sell_luong //= 10
            if buy_luong and sell_luong:
                result["SJC"] = {
                    "buy": buy_luong,
                    "sell": sell_luong,
                    "source": "DOJI (HN Lẻ)"
                }
                
        # 9999 Ring gold: Nhẫn Tròn 9999 Hưng Thịnh Vượng
        item_9999 = soup.find("Row", attrs={"Key": "nhanhung1chi"})
        if item_9999:
            buy  = _parse_price(item_9999.get("Buy", "0"))
            sell = _parse_price(item_9999.get("Sell", "0"))
            if buy > 100_000:
                buy //= 10
                sell //= 10
            if buy and sell:
                result["9999"] = {
                    "buy": buy,
                    "sell": sell,
                    "source": "DOJI (Nhẫn 9999)"
                }
    except Exception as e:
        logger.warning(f"DOJI fetch failed: {e}")

    return result


# ── Combined fetch ───────────────────────────────────────────────

async def fetch_all_prices() -> dict[str, dict]:
    """
    Fetch SJC + 9999 using DOJI API directly since SJC/PNJ/BTMC scrape is frequently blocked.
    Returns: {"SJC": {...}, "9999": {...}}
    """
    return await fetch_doji()
