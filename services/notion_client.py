"""
services/notion_client.py
Thin wrapper around the Notion API for all 4 databases.
"""
from __future__ import annotations
import logging
from datetime import datetime, date
from typing import Any
import httpx
from config import (
    NOTION_TOKEN,
    NOTION_DB_PRICES, NOTION_DB_TRADES,
    NOTION_DB_PORTFOLIO, NOTION_DB_ALERTS,
)

logger = logging.getLogger(__name__)

BASE = "https://api.notion.com/v1"
HEADERS = {
    "Authorization": f"Bearer {NOTION_TOKEN}",
    "Notion-Version": "2022-06-28",
    "Content-Type": "application/json",
}


# ── Low-level helpers ────────────────────────────────────────────

async def _post(path: str, body: dict) -> dict:
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.post(f"{BASE}{path}", headers=HEADERS, json=body)
        r.raise_for_status()
        return r.json()


async def _patch(path: str, body: dict) -> dict:
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.patch(f"{BASE}{path}", headers=HEADERS, json=body)
        r.raise_for_status()
        return r.json()


async def _query(db_id: str, filter_: dict | None = None,
                 sorts: list | None = None, page_size: int = 50) -> list[dict]:
    body: dict[str, Any] = {"page_size": page_size}
    if filter_:
        body["filter"] = filter_
    if sorts:
        body["sorts"] = sorts
    data = await _post(f"/databases/{db_id}/query", body)
    return data.get("results", [])


# ── Gold Prices DB ───────────────────────────────────────────────

async def save_price(gold_type: str, buy: int, sell: int, source: str) -> None:
    """Insert a new price record."""
    await _post("/pages", {
        "parent": {"database_id": NOTION_DB_PRICES},
        "properties": {
            "date":       {"date": {"start": datetime.now().isoformat()}},
            "gold_type":  {"select": {"name": gold_type}},
            "buy_price":  {"number": buy},
            "sell_price": {"number": sell},
            "source":     {"select": {"name": source}},
        },
    })


async def get_latest_prices() -> dict[str, dict]:
    """Return {gold_type: {buy, sell, updated_at}} for the most recent entry of each type."""
    results: dict[str, dict] = {}
    for gold_type in ("SJC", "9999"):
        rows = await _query(
            NOTION_DB_PRICES,
            filter_={"property": "gold_type", "select": {"equals": gold_type}},
            sorts=[{"property": "date", "direction": "descending"}],
            page_size=1,
        )
        if rows:
            p = rows[0]["properties"]
            results[gold_type] = {
                "buy":        p["buy_price"]["number"],
                "sell":       p["sell_price"]["number"],
                "source":     p["source"]["select"]["name"],
                "updated_at": p["date"]["date"]["start"],
            }
    return results


async def get_price_history(gold_type: str, limit: int = 14) -> list[dict]:
    rows = await _query(
        NOTION_DB_PRICES,
        filter_={"property": "gold_type", "select": {"equals": gold_type}},
        sorts=[{"property": "date", "direction": "descending"}],
        page_size=limit,
    )
    history = []
    for row in rows:
        p = row["properties"]
        history.append({
            "date":  p["date"]["date"]["start"],
            "buy":   p["buy_price"]["number"],
            "sell":  p["sell_price"]["number"],
        })
    return history


# ── Trades DB ────────────────────────────────────────────────────

async def save_trade(gold_type: str, action: str, weight: float,
                     price: int, fee: int, note: str = "") -> str:
    """Insert a trade. Returns the new page ID."""
    total = int(weight * price + fee) if action == "BUY" else int(weight * price - fee)
    page = await _post("/pages", {
        "parent": {"database_id": NOTION_DB_TRADES},
        "properties": {
            "trade_id":      {"title": [{"text": {"content": f"{action}-{gold_type}-{datetime.now().strftime('%Y%m%d%H%M%S')}"}}]},
            "gold_type":     {"select": {"name": gold_type}},
            "action":        {"select": {"name": action}},
            "weight":        {"number": weight},
            "price_per_chi": {"number": price},
            "total_value":   {"number": total},
            "fee":           {"number": fee},
            "trade_date":    {"date": {"start": datetime.now().isoformat()}},
            "note":          {"rich_text": [{"text": {"content": note}}]},
        },
    })
    return page["id"]


async def get_recent_trades(limit: int = 10) -> list[dict]:
    rows = await _query(
        NOTION_DB_TRADES,
        sorts=[{"property": "trade_date", "direction": "descending"}],
        page_size=limit,
    )
    trades = []
    for row in rows:
        p = row["properties"]
        trades.append({
            "id":         row["id"][:8],
            "gold_type":  p["gold_type"]["select"]["name"],
            "action":     p["action"]["select"]["name"],
            "weight":     p["weight"]["number"],
            "price":      p["price_per_chi"]["number"],
            "total":      p["total_value"]["number"],
            "date":       p["trade_date"]["date"]["start"][:10],
        })
    return trades


# ── Portfolio DB ─────────────────────────────────────────────────

async def get_portfolio() -> list[dict]:
    """Return all portfolio positions."""
    rows = await _query(NOTION_DB_PORTFOLIO)
    positions = []
    for row in rows:
        p = row["properties"]
        positions.append({
            "page_id":       row["id"],
            "gold_type":     p["gold_type"]["title"][0]["text"]["content"],
            "total_weight":  p["total_weight"]["number"] or 0,
            "avg_buy_price": p["avg_buy_price"]["number"] or 0,
            "total_cost":    p["total_cost"]["number"] or 0,
        })
    return positions


async def update_portfolio(page_id: str, total_weight: float,
                           avg_buy_price: float, total_cost: int) -> None:
    await _patch(f"/pages/{page_id}", {
        "properties": {
            "total_weight":  {"number": total_weight},
            "avg_buy_price": {"number": avg_buy_price},
            "total_cost":    {"number": total_cost},
        }
    })


# ── Alerts DB ────────────────────────────────────────────────────

async def save_alert(gold_type: str, alert_type: str, target_price: int) -> str:
    page = await _post("/pages", {
        "parent": {"database_id": NOTION_DB_ALERTS},
        "properties": {
            "alert_id":    {"title": [{"text": {"content": f"ALERT-{datetime.now().strftime('%Y%m%d%H%M%S')}"}}]},
            "gold_type":   {"select": {"name": gold_type}},
            "alert_type":  {"select": {"name": alert_type}},
            "target_price":{"number": target_price},
            "is_active":   {"checkbox": True},
        },
    })
    return page["id"]


async def get_active_alerts() -> list[dict]:
    rows = await _query(
        NOTION_DB_ALERTS,
        filter_={"property": "is_active", "checkbox": {"equals": True}},
    )
    alerts = []
    for row in rows:
        p = row["properties"]
        alerts.append({
            "page_id":      row["id"],
            "alert_id":     p["alert_id"]["title"][0]["text"]["content"],
            "short_id":     row["id"][:8],
            "gold_type":    p["gold_type"]["select"]["name"],
            "alert_type":   p["alert_type"]["select"]["name"],
            "target_price": p["target_price"]["number"],
        })
    return alerts


async def deactivate_alert(page_id: str) -> None:
    await _patch(f"/pages/{page_id}", {
        "properties": {
            "is_active":    {"checkbox": False},
            "triggered_at": {"date": {"start": datetime.now().isoformat()}},
        }
    })


async def delete_alert_by_short_id(short_id: str) -> bool:
    alerts = await get_active_alerts()
    for a in alerts:
        if a["short_id"] == short_id:
            await deactivate_alert(a["page_id"])
            return True
    return False
