"""
handlers/portfolio_handler.py
/vi, /pnl
"""
from __future__ import annotations
import logging
from telegram import Update
from telegram.ext import ContextTypes
from telegram.constants import ParseMode

from services.notion_client import get_portfolio, get_latest_prices
from services.pnl_calculator import calc_position_pnl, calc_portfolio_pnl
from utils.formatters import build_pnl_message, fmt_price, fmt_weight
from utils.parsers import parse_gold_type, ParseError

logger = logging.getLogger(__name__)


async def cmd_vi(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    """/vi — tổng quan ví vàng không kèm PNL."""
    msg = await update.message.reply_text("⏳ Đang tải ví...")

    portfolio = await get_portfolio()
    if not portfolio or all(p["total_weight"] <= 0 for p in portfolio):
        await msg.edit_text("📭 Ví của bạn đang trống.\n\nDùng `/mua` để ghi lệnh mua đầu tiên!")
        return

    lines = ["🏦 *VÍ VÀNG*\n"]
    icons = {"SJC": "🏅", "9999": "💍"}
    for p in portfolio:
        if p["total_weight"] <= 0:
            continue
        icon = icons.get(p["gold_type"], "🥇")
        lines.append(
            f"{icon} *{p['gold_type']}*\n"
            f"  Số lượng:   `{fmt_weight(p['total_weight'])}`\n"
            f"  Giá TB mua: `{fmt_price(p['avg_buy_price'])}/chỉ`\n"
            f"  Vốn đầu tư: `{p['total_cost']:,}đ`"
        )

    lines.append("\nDùng `/pnl` để xem lãi/lỗ realtime.")
    await msg.edit_text("\n".join(lines), parse_mode=ParseMode.MARKDOWN)


async def cmd_pnl(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    """
    /pnl       — PNL toàn bộ ví
    /pnl sjc   — PNL chỉ SJC
    /pnl 9999  — PNL chỉ nhẫn 9999
    """
    filter_type: str | None = None
    if ctx.args:
        try:
            filter_type = parse_gold_type(ctx.args[0])
        except ParseError as e:
            await update.message.reply_text(str(e), parse_mode=ParseMode.MARKDOWN)
            return

    msg = await update.message.reply_text("⏳ Đang tính PNL...")

    portfolio = await get_portfolio()
    prices    = await get_latest_prices()

    if not prices:
        await msg.edit_text("❌ Không lấy được giá hiện tại. Thử lại sau.")
        return

    if filter_type:
        portfolio = [p for p in portfolio if p["gold_type"] == filter_type]

    positions = []
    for p in portfolio:
        if p["total_weight"] <= 0:
            continue
        gt = p["gold_type"]
        if gt not in prices:
            continue
        current_sell = prices[gt]["sell"]
        pos_pnl = calc_position_pnl(
            gold_type      = gt,
            total_weight   = p["total_weight"],
            avg_buy_price  = p["avg_buy_price"],
            total_cost     = p["total_cost"],
            current_price  = current_sell,
        )
        positions.append(pos_pnl)

    if not positions:
        await msg.edit_text("📭 Không có vị thế nào để tính PNL.")
        return

    portfolio_pnl = calc_portfolio_pnl(positions)
    text = build_pnl_message(portfolio_pnl)
    await msg.edit_text(text, parse_mode=ParseMode.MARKDOWN)
