"""
handlers/alert_handler.py
/alert, /alerts, /delalert
"""
from __future__ import annotations
import logging
from telegram import Update
from telegram.ext import ContextTypes
from telegram.constants import ParseMode

from services.notion_client import (
    save_alert, get_active_alerts, delete_alert_by_short_id,
)
from utils.formatters import build_alerts_message, fmt_price
from utils.parsers import parse_alert_args, ParseError

logger = logging.getLogger(__name__)


async def cmd_alert(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    """
    /alert sjc above 8700
    /alert 9999 below 8100
    """
    try:
        gold_type, alert_type, target = parse_alert_args(ctx.args or [])
    except ParseError as e:
        await update.message.reply_text(str(e), parse_mode=ParseMode.MARKDOWN)
        return

    await save_alert(gold_type, alert_type, target)

    direction = "vượt qua" if alert_type == "ABOVE" else "xuống dưới"
    await update.message.reply_text(
        f"✅ *Alert đã đặt!*\n\n"
        f"Bạn sẽ được báo khi *{gold_type}* {direction} *{fmt_price(target)}/chỉ*.",
        parse_mode=ParseMode.MARKDOWN,
    )


async def cmd_alerts(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    """/alerts — xem tất cả alert đang bật."""
    msg = await update.message.reply_text("⏳ Đang tải...")
    alerts = await get_active_alerts()
    text   = build_alerts_message(alerts)
    await msg.edit_text(text, parse_mode=ParseMode.MARKDOWN)


async def cmd_delalert(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    """
    /delalert <id>   — xóa alert theo short_id
    /delalert all    — xóa toàn bộ (coming soon)
    """
    if not ctx.args:
        await update.message.reply_text(
            "❌ Thiếu ID!\nDùng `/alerts` để xem danh sách, rồi `/delalert <id>`.",
            parse_mode=ParseMode.MARKDOWN,
        )
        return

    short_id = ctx.args[0].strip()
    msg = await update.message.reply_text("⏳ Đang xóa...")

    deleted = await delete_alert_by_short_id(short_id)
    if deleted:
        await msg.edit_text(f"🗑 Alert `{short_id}` đã được xóa.", parse_mode=ParseMode.MARKDOWN)
    else:
        await msg.edit_text(
            f"❌ Không tìm thấy alert `{short_id}`.\nDùng `/alerts` để xem danh sách.",
            parse_mode=ParseMode.MARKDOWN,
        )
