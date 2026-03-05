"""
Gold Wallet Bot — main entry point
"""
import logging
import asyncio
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    filters, ConversationHandler
)
from handlers.price_handler import cmd_gia, cmd_lichsu
from handlers.trade_handler import cmd_mua, cmd_ban, cmd_lichgd
from handlers.portfolio_handler import cmd_vi, cmd_pnl
from handlers.alert_handler import cmd_alert, cmd_alerts, cmd_delalert
from handlers.help_handler import cmd_start, cmd_help
from services.scheduler import start_scheduler
from config import BOT_TOKEN

logging.basicConfig(
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


async def _post_init(app: Application) -> None:
    # Start scheduler inside the running event loop
    start_scheduler(app)


def main() -> None:
    app = Application.builder().token(BOT_TOKEN).post_init(_post_init).build()

    # ── Price commands ──────────────────────────────────────────
    app.add_handler(CommandHandler("gia", cmd_gia))
    app.add_handler(CommandHandler("lichsu", cmd_lichsu))

    # ── Trade commands ──────────────────────────────────────────
    app.add_handler(CommandHandler("mua", cmd_mua))
    app.add_handler(CommandHandler("ban", cmd_ban))
    app.add_handler(CommandHandler("lichgd", cmd_lichgd))

    # ── Portfolio & PNL ─────────────────────────────────────────
    app.add_handler(CommandHandler("vi", cmd_vi))
    app.add_handler(CommandHandler("pnl", cmd_pnl))

    # ── Alert commands ──────────────────────────────────────────
    app.add_handler(CommandHandler("alert", cmd_alert))
    app.add_handler(CommandHandler("alerts", cmd_alerts))
    app.add_handler(CommandHandler("delalert", cmd_delalert))

    # ── Help ────────────────────────────────────────────────────
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))

    logger.info("🥇 Gold Wallet Bot started!")
    # Python 3.12+ no longer auto-creates an event loop; set one explicitly
    # so telegram's internal asyncio.get_event_loop() calls don't raise RuntimeError
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
