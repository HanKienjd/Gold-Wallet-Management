"""
handlers/price_handler.py
/gia, /lichsu
"""
from __future__ import annotations
import logging
from telegram import Update
from telegram.ext import ContextTypes
from telegram.constants import ParseMode

from services.notion_client import get_latest_prices, get_price_history
from services.price_fetcher import fetch_all_prices
from services.notion_client import save_price
from utils.formatters import build_price_message, build_history_message
from utils.parsers import parse_gold_type, ParseError

logger = logging.getLogger(__name__)


async def cmd_gia(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    """
    /gia           — xem giá cả 2 loại
    /gia sjc       — chỉ SJC
    /gia 9999      — chỉ nhẫn 9999
    """
    msg = await update.message.reply_text("⏳ Đang lấy giá...")

    # Nếu có args, filter theo loại
    filter_type: str | None = None
    if ctx.args:
        try:
            filter_type = parse_gold_type(ctx.args[0])
        except ParseError as e:
            await msg.edit_text(str(e), parse_mode=ParseMode.MARKDOWN)
            return

    # Thử lấy từ Notion (cache), nếu không có thì fetch live
    prices = await get_latest_prices()

    if not prices:
        await msg.edit_text("📡 Đang fetch giá mới...")
        prices = await fetch_all_prices()
        for gt, data in prices.items():
            await save_price(gt, data["buy"], data["sell"], data["source"])

    if not prices:
        await msg.edit_text("❌ Không thể lấy giá vàng lúc này. Thử lại sau.")
        return

    if filter_type:
        prices = {k: v for k, v in prices.items() if k == filter_type}

    text = build_price_message(prices)
    await msg.edit_text(text, parse_mode=ParseMode.MARKDOWN)


async def cmd_lichsu(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    """
    /lichsu        — lịch sử giá cả 2 loại (7 ngày)
    /lichsu sjc 14 — SJC 14 ngày gần nhất
    """
    gold_type = "SJC"
    limit = 7

    if ctx.args:
        try:
            gold_type = parse_gold_type(ctx.args[0])
        except ParseError:
            # Có thể args[0] là số
            try:
                limit = int(ctx.args[0])
            except ValueError:
                pass

    if len(ctx.args) >= 2:
        try:
            limit = int(ctx.args[1])
        except ValueError:
            pass

    limit = min(max(limit, 1), 30)  # clamp 1–30

    msg = await update.message.reply_text("⏳ Đang tải lịch sử...")
    history = await get_price_history(gold_type, limit)

    if not history:
        await msg.edit_text(f"📭 Chưa có dữ liệu lịch sử cho {gold_type}.")
        return

    text = build_history_message(gold_type, history)
    await msg.edit_text(text, parse_mode=ParseMode.MARKDOWN)
