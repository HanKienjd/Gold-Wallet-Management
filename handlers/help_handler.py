"""
handlers/help_handler.py
/start, /help
"""
from telegram import Update
from telegram.ext import ContextTypes
from telegram.constants import ParseMode

HELP_TEXT = """
🥇 *GOLD WALLET BOT*

━━━━━━━━━━━━━━━━━━
💹 *GIÁ VÀNG*
`/gia` — Giá cả 2 loại
`/gia sjc` — Chỉ SJC
`/gia 9999` — Chỉ nhẫn 9999
`/lichsu sjc 7` — Lịch sử 7 ngày

━━━━━━━━━━━━━━━━━━
🔄 *GIAO DỊCH*
`/mua sjc 2 8550` — Mua 2 chỉ SJC @ 8,550k
`/ban 9999 1 8320` — Bán 1 chỉ 9999 @ 8,320k
`/lichgd` — 10 lệnh gần nhất
`/lichgd 20` — 20 lệnh gần nhất

━━━━━━━━━━━━━━━━━━
📊 *PNL & VÍ*
`/vi` — Xem ví vàng hiện tại
`/pnl` — Lãi/lỗ toàn bộ
`/pnl sjc` — PNL chỉ SJC

━━━━━━━━━━━━━━━━━━
🔔 *CẢNH BÁO GIÁ*
`/alert sjc above 8700` — Báo khi SJC > 8,700k
`/alert 9999 below 8100` — Báo khi 9999 < 8,100k
`/alerts` — Danh sách alert đang bật
`/delalert <id>` — Xóa alert

━━━━━━━━━━━━━━━━━━
💡 _Giá tự động cập nhật mỗi 30 phút._
_Đơn vị giá: nghìn đồng/chỉ (k/chỉ)_
""".strip()


async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    name = update.effective_user.first_name or "bạn"
    await update.message.reply_text(
        f"👋 Chào *{name}*!\n\n"
        f"Tôi là *Gold Wallet Bot* — giúp bạn theo dõi vàng SJC & nhẫn 9999 📈\n\n"
        f"Gõ /help để xem danh sách lệnh.",
        parse_mode=ParseMode.MARKDOWN,
    )


async def cmd_help(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(HELP_TEXT, parse_mode=ParseMode.MARKDOWN)
