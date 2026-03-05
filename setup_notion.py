#!/usr/bin/env python3
"""
setup_notion.py
Tự động tạo 4 Notion databases cho Gold Wallet Bot.

Chạy:
    python setup_notion.py

Yêu cầu:
    - NOTION_TOKEN trong .env (hoặc export trực tiếp)
    - Một Notion Page ID làm nơi chứa các databases
      (Xem hướng dẫn lấy PAGE_ID ở cuối file)
"""

import asyncio
import json
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
import httpx

load_dotenv()

NOTION_TOKEN = os.getenv("NOTION_TOKEN", "")
BASE = "https://api.notion.com/v1"
HEADERS = {
    "Authorization": f"Bearer {NOTION_TOKEN}",
    "Notion-Version": "2022-06-28",
    "Content-Type": "application/json",
}

# ── ANSI colors ──────────────────────────────────────────────────
G  = "\033[92m"   # green
Y  = "\033[93m"   # yellow
R  = "\033[91m"   # red
B  = "\033[94m"   # blue
C  = "\033[96m"   # cyan
W  = "\033[97m"   # white bold
RS = "\033[0m"    # reset


def ok(msg):   print(f"  {G}✓{RS} {msg}")
def info(msg): print(f"  {B}•{RS} {msg}")
def warn(msg): print(f"  {Y}⚠{RS}  {msg}")
def err(msg):  print(f"  {R}✗{RS} {msg}")
def header(msg): print(f"\n{W}{msg}{RS}")
def divider():   print(f"  {'─' * 50}")


# ── Notion API helpers ───────────────────────────────────────────

async def api_post(path: str, body: dict) -> dict:
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.post(f"{BASE}{path}", headers=HEADERS, json=body)
        if r.status_code not in (200, 201):
            raise RuntimeError(f"Notion API error {r.status_code}: {r.text[:300]}")
        return r.json()


async def api_get(path: str) -> dict:
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.get(f"{BASE}{path}", headers=HEADERS)
        r.raise_for_status()
        return r.json()


# ── Property schema builders ─────────────────────────────────────

def prop_title(name="Name"):
    return {name: {"title": {}}}

def prop_number(name):
    return {name: {"number": {"format": "number_with_commas"}}}

def prop_select(name, options: list[tuple[str, str]]):
    """options: [(label, color), ...]"""
    return {name: {"select": {"options": [
        {"name": n, "color": c} for n, c in options
    ]}}}

def prop_date(name):
    return {name: {"date": {}}}

def prop_checkbox(name):
    return {name: {"checkbox": {}}}

def prop_text(name):
    return {name: {"rich_text": {}}}

def prop_created_time(name):
    return {name: {"created_time": {}}}


# ── Database schemas ─────────────────────────────────────────────

def schema_gold_prices() -> dict:
    props = {}
    props.update(prop_title("date_label"))        # Title (bắt buộc)
    props.update(prop_select("gold_type", [
        ("SJC",  "yellow"),
        ("9999", "blue"),
    ]))
    props.update(prop_number("buy_price"))
    props.update(prop_number("sell_price"))
    props.update(prop_select("source", [
        ("SJC",  "yellow"),
        ("BTMC", "green"),
        ("PNJ",  "pink"),
    ]))
    props.update(prop_date("date"))
    props.update(prop_created_time("updated_at"))
    return props


def schema_trades() -> dict:
    props = {}
    props.update(prop_title("trade_id"))
    props.update(prop_select("gold_type", [
        ("SJC",  "yellow"),
        ("9999", "blue"),
    ]))
    props.update(prop_select("action", [
        ("BUY",  "green"),
        ("SELL", "red"),
    ]))
    props.update(prop_number("weight"))           # chỉ
    props.update(prop_number("price_per_chi"))    # k/chỉ
    props.update(prop_number("total_value"))      # VNĐ
    props.update(prop_number("fee"))              # VNĐ
    props.update(prop_date("trade_date"))
    props.update(prop_text("note"))
    return props


def schema_portfolio() -> dict:
    props = {}
    props.update(prop_title("gold_type"))         # "SJC" hoặc "9999"
    props.update(prop_number("total_weight"))     # chỉ
    props.update(prop_number("avg_buy_price"))    # k/chỉ
    props.update(prop_number("total_cost"))       # VNĐ
    return props


def schema_alerts() -> dict:
    props = {}
    props.update(prop_title("alert_id"))
    props.update(prop_select("gold_type", [
        ("SJC",  "yellow"),
        ("9999", "blue"),
    ]))
    props.update(prop_select("alert_type", [
        ("ABOVE", "green"),
        ("BELOW", "red"),
    ]))
    props.update(prop_number("target_price"))
    props.update(prop_checkbox("is_active"))
    props.update(prop_date("triggered_at"))
    return props


# ── Database creator ─────────────────────────────────────────────

async def create_database(
    parent_page_id: str,
    title: str,
    icon: str,
    properties: dict,
    description: str = "",
) -> str:
    """Tạo một database, trả về database_id."""
    body = {
        "parent": {"type": "page_id", "page_id": parent_page_id},
        "icon":   {"type": "emoji", "emoji": icon},
        "title":  [{"type": "text", "text": {"content": title}}],
        "properties": properties,
    }
    if description:
        body["description"] = [{"type": "text", "text": {"content": description}}]

    result = await api_post("/databases", body)
    return result["id"].replace("-", "")


# ── Seed portfolio with 2 rows ───────────────────────────────────

async def seed_portfolio(db_id: str) -> None:
    """Tạo 2 dòng mặc định SJC + 9999 trong Portfolio."""
    for gold_type in ("SJC", "9999"):
        await api_post("/pages", {
            "parent": {"database_id": db_id},
            "properties": {
                "gold_type":     {"title": [{"text": {"content": gold_type}}]},
                "total_weight":  {"number": 0},
                "avg_buy_price": {"number": 0},
                "total_cost":    {"number": 0},
            },
        })


# ── Validate token ───────────────────────────────────────────────

async def validate_token() -> str:
    """Kiểm tra token hợp lệ, trả về tên integration."""
    try:
        data = await api_get("/users/me")
        name = data.get("name") or data.get("bot", {}).get("owner", {}).get("user", {}).get("name", "Unknown")
        return name
    except Exception as e:
        raise RuntimeError(f"Token không hợp lệ: {e}")


async def validate_page(page_id: str) -> str:
    """Kiểm tra page tồn tại và có thể truy cập, trả về title."""
    try:
        data = await api_get(f"/pages/{page_id}")
        props = data.get("properties", {})
        # Lấy title từ page
        for key in ("title", "Title", "Name"):
            if key in props:
                rich = props[key].get("title", [])
                if rich:
                    return rich[0]["text"]["content"]
        return "Untitled"
    except Exception:
        raise RuntimeError(
            f"Không tìm thấy page '{page_id}'.\n"
            "  Đảm bảo bạn đã share page với integration!"
        )


# ── .env writer ──────────────────────────────────────────────────

def update_env_file(db_ids: dict[str, str]) -> None:
    """Ghi database IDs vào .env."""
    env_path = Path(".env")

    if not env_path.exists():
        # Copy từ .env.example nếu có
        example = Path(".env.example")
        if example.exists():
            env_path.write_text(example.read_text())
        else:
            env_path.write_text("")

    content = env_path.read_text()
    lines = content.splitlines()
    updated_keys = set()

    mapping = {
        "NOTION_DB_PRICES":    db_ids["prices"],
        "NOTION_DB_TRADES":    db_ids["trades"],
        "NOTION_DB_PORTFOLIO": db_ids["portfolio"],
        "NOTION_DB_ALERTS":    db_ids["alerts"],
    }

    new_lines = []
    for line in lines:
        replaced = False
        for key, val in mapping.items():
            if line.startswith(f"{key}=") or line.startswith(f"# {key}="):
                new_lines.append(f"{key}={val}")
                updated_keys.add(key)
                replaced = True
                break
        if not replaced:
            new_lines.append(line)

    # Thêm các key chưa có
    for key, val in mapping.items():
        if key not in updated_keys:
            new_lines.append(f"{key}={val}")

    env_path.write_text("\n".join(new_lines) + "\n")


# ── Main ─────────────────────────────────────────────────────────

async def main():
    print(f"""
{C}╔══════════════════════════════════════════════╗
║   🥇  Gold Wallet Bot — Notion Setup         ║
╚══════════════════════════════════════════════╝{RS}""")

    # 1. Kiểm tra token
    header("1. Kiểm tra Notion Token")
    if not NOTION_TOKEN:
        err("NOTION_TOKEN chưa được set trong .env!")
        err("Vào https://notion.so/my-integrations để tạo integration.")
        sys.exit(1)

    try:
        name = await validate_token()
        ok(f"Token hợp lệ — integration: {C}{name}{RS}")
    except RuntimeError as e:
        err(str(e))
        sys.exit(1)

    # 2. Lấy Parent Page ID
    header("2. Nhập Parent Page ID")
    info("Mở Notion → tạo một page mới (ví dụ: 'Gold Bot DB')")
    info("Share page đó với integration của bạn")
    info("Copy URL: notion.so/Ten-Page-<PAGE_ID>?v=...")
    info("PAGE_ID là chuỗi hex 32 ký tự ở cuối URL (bỏ dấu gạch ngang)\n")

    page_id = os.getenv("NOTION_PARENT_PAGE_ID", "").strip()
    if not page_id:
        page_id = input(f"  {Y}►{RS} Nhập Page ID: ").strip().replace("-", "")

    if len(page_id) != 32:
        err(f"Page ID không hợp lệ (cần 32 ký tự, nhận được {len(page_id)})")
        sys.exit(1)

    try:
        page_title = await validate_page(page_id)
        ok(f"Page tìm thấy: {C}{page_title}{RS}")
    except RuntimeError as e:
        err(str(e))
        sys.exit(1)

    # 3. Tạo databases
    header("3. Tạo Databases")
    divider()

    databases = [
        {
            "key":    "prices",
            "title":  "💹 Gold Prices",
            "icon":   "💹",
            "desc":   "Lịch sử giá vàng SJC và Nhẫn 9999",
            "schema": schema_gold_prices(),
        },
        {
            "key":    "trades",
            "title":  "📋 Trades",
            "icon":   "📋",
            "desc":   "Lịch sử giao dịch mua/bán",
            "schema": schema_trades(),
        },
        {
            "key":    "portfolio",
            "title":  "🏦 Portfolio",
            "icon":   "🏦",
            "desc":   "Vị thế vàng hiện tại",
            "schema": schema_portfolio(),
        },
        {
            "key":    "alerts",
            "title":  "🔔 Price Alerts",
            "icon":   "🔔",
            "desc":   "Cảnh báo giá vàng",
            "schema": schema_alerts(),
        },
    ]

    db_ids: dict[str, str] = {}

    for db in databases:
        print(f"\n  {Y}→{RS} Đang tạo {db['title']}...", end="", flush=True)
        try:
            db_id = await create_database(
                parent_page_id = page_id,
                title          = db["title"],
                icon           = db["icon"],
                properties     = db["schema"],
                description    = db["desc"],
            )
            db_ids[db["key"]] = db_id
            print(f"\r  {G}✓{RS} {db['title']} — {C}{db_id[:8]}...{RS}")
        except Exception as e:
            print()
            err(f"Lỗi tạo {db['title']}: {e}")
            sys.exit(1)

    # 4. Seed portfolio
    header("4. Khởi tạo Portfolio")
    print(f"\n  {Y}→{RS} Thêm 2 dòng SJC + 9999...", end="", flush=True)
    try:
        await seed_portfolio(db_ids["portfolio"])
        print(f"\r  {G}✓{RS} Portfolio đã có 2 dòng: SJC và 9999")
    except Exception as e:
        warn(f"Không seed được portfolio: {e}")
        info("Bạn có thể thêm tay 2 dòng SJC và 9999 trong Notion.")

    # 5. Ghi vào .env
    header("5. Cập nhật .env")
    try:
        update_env_file(db_ids)
        ok(f".env đã được cập nhật tự động")
    except Exception as e:
        warn(f"Không ghi được .env: {e}")
        info("Hãy tự thêm các dòng sau vào .env:")

    # 6. In kết quả
    header("6. Kết quả")
    divider()
    print(f"""
  {W}Database IDs (đã ghi vào .env):{RS}

  NOTION_DB_PRICES    = {C}{db_ids['prices']}{RS}
  NOTION_DB_TRADES    = {C}{db_ids['trades']}{RS}
  NOTION_DB_PORTFOLIO = {C}{db_ids['portfolio']}{RS}
  NOTION_DB_ALERTS    = {C}{db_ids['alerts']}{RS}
""")
    divider()
    print(f"""
  {G}✅ Setup hoàn tất!{RS}

  Bước tiếp theo:
  {Y}1.{RS} Kiểm tra lại .env có đủ TELEGRAM_BOT_TOKEN chưa
  {Y}2.{RS} Chạy bot: {W}python main.py{RS}
  {Y}3.{RS} Trong Telegram, gõ /start để bắt đầu

  {B}Notion page:{RS} https://notion.so/{page_id}
""")


# ── Entry point ──────────────────────────────────────────────────

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print(f"\n\n  {Y}Đã hủy.{RS}\n")


# ─────────────────────────────────────────────────────────────────
# HƯỚNG DẪN LẤY PAGE ID
# ─────────────────────────────────────────────────────────────────
#
# 1. Mở Notion, tạo một page mới (ví dụ đặt tên "Gold Bot")
#
# 2. Click nút "Share" (góc trên phải) → "Invite" → tìm tên
#    integration của bạn → "Invite"
#
# 3. Copy URL của page, ví dụ:
#    https://www.notion.so/Gold-Bot-abc123def456789012345678901234ab
#                                    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#                                    Đây là Page ID (32 ký tự hex)
#
# 4. Hoặc thêm vào .env:
#    NOTION_PARENT_PAGE_ID=abc123def456789012345678901234ab
#    (script sẽ tự đọc, không cần nhập tay)
#
# ─────────────────────────────────────────────────────────────────
