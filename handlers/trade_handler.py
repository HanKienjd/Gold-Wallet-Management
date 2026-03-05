"""
handlers/trade_handler.py
/mua, /ban, /lichgd
"""
from __future__ import annotations
import logging
from telegram import Update
from telegram.ext import ContextTypes
from telegram.constants import ParseMode

from services.notion_client import (
    save_trade, get_recent_trades,
    get_portfolio, update_portfolio,
)
from services.pnl_calculator import calc_new_avg_price, calc_after_sell
from utils.formatters import build_trade_confirm, build_trades_message
from utils.parsers import parse_trade_args, ParseError
from config import DEFAULT_FEE

logger = logging.getLogger(__name__)


async def cmd_mua(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    """
    /mua sjc 2 8550
    /mua 9999 1.5 8300
    """
    try:
        gold_type, weight, price = parse_trade_args(ctx.args or [])
    except ParseError as e:
        await update.message.reply_text(str(e), parse_mode=ParseMode.MARKDOWN)
        return

    msg = await update.message.reply_text("⏳ Đang ghi lệnh...")

    # Lấy note nếu có (arg thứ 4)
    note = " ".join(ctx.args[3:]) if ctx.args and len(ctx.args) > 3 else ""

    # Ghi trade vào Notion
    await save_trade(gold_type, "BUY", weight, price, DEFAULT_FEE, note)

    # Cập nhật portfolio
    portfolio = await get_portfolio()
    position  = next((p for p in portfolio if p["gold_type"] == gold_type), None)

    if position:
        new_avg, new_weight = calc_new_avg_price(
            position["total_weight"], position["avg_buy_price"],
            weight, price,
        )
        new_cost = int(new_weight * new_avg * 1000) + DEFAULT_FEE
        await update_portfolio(position["page_id"], new_weight, new_avg, new_cost)
    # else: Portfolio được tạo thủ công trong Notion, rollup sẽ tự tính

    text = build_trade_confirm("BUY", gold_type, weight, price, DEFAULT_FEE)
    await msg.edit_text(text, parse_mode=ParseMode.MARKDOWN)
    logger.info(f"BUY {weight} chỉ {gold_type} @ {price}k")


async def cmd_ban(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    """
    /ban sjc 1 8600
    /ban 9999 0.5 8350
    """
    try:
        gold_type, weight, price = parse_trade_args(ctx.args or [])
    except ParseError as e:
        await update.message.reply_text(str(e), parse_mode=ParseMode.MARKDOWN)
        return

    msg = await update.message.reply_text("⏳ Đang ghi lệnh...")

    # Kiểm tra đủ số dư không
    portfolio = await get_portfolio()
    position  = next((p for p in portfolio if p["gold_type"] == gold_type), None)

    if position and position["total_weight"] < weight:
        await msg.edit_text(
            f"❌ Không đủ vàng!\n"
            f"Bạn chỉ có *{position['total_weight']:g} chỉ* {gold_type}.",
            parse_mode=ParseMode.MARKDOWN,
        )
        return

    note = " ".join(ctx.args[3:]) if ctx.args and len(ctx.args) > 3 else ""
    await save_trade(gold_type, "SELL", weight, price, DEFAULT_FEE, note)

    # Cập nhật portfolio
    if position:
        new_weight, new_avg, new_cost, realized_pnl = calc_after_sell(
            position["total_weight"], position["avg_buy_price"],
            position["total_cost"], weight, price, DEFAULT_FEE,
        )
        await update_portfolio(position["page_id"], new_weight, new_avg, new_cost)

    text = build_trade_confirm("SELL", gold_type, weight, price, DEFAULT_FEE)

    if position:
        from utils.formatters import fmt_vnd, fmt_pct
        _, _, _, realized_pnl = calc_after_sell(
            position["total_weight"], position["avg_buy_price"],
            position["total_cost"], weight, price, DEFAULT_FEE,
        )
        pnl_pct = realized_pnl / position["total_cost"] * 100 if position["total_cost"] else 0
        text += f"\n\n💰 Lãi/lỗ lệnh: *{fmt_vnd(realized_pnl)}* ({fmt_pct(pnl_pct)})"

    await msg.edit_text(text, parse_mode=ParseMode.MARKDOWN)
    logger.info(f"SELL {weight} chỉ {gold_type} @ {price}k")


async def cmd_lichgd(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    """
    /lichgd     — 10 lệnh gần nhất
    /lichgd 20  — 20 lệnh gần nhất
    """
    limit = 10
    if ctx.args:
        try:
            limit = min(int(ctx.args[0]), 30)
        except ValueError:
            pass

    msg = await update.message.reply_text("⏳ Đang tải...")
    trades = await get_recent_trades(limit)
    text   = build_trades_message(trades)
    await msg.edit_text(text, parse_mode=ParseMode.MARKDOWN)
