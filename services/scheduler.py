"""
services/scheduler.py
APScheduler: tự động fetch giá + kiểm tra alert định kỳ.
"""
from __future__ import annotations
import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from telegram.ext import Application
from config import PRICE_FETCH_INTERVAL_MIN

logger = logging.getLogger(__name__)


def start_scheduler(app: Application) -> None:
    scheduler = AsyncIOScheduler(timezone="Asia/Ho_Chi_Minh")

    scheduler.add_job(
        _fetch_and_save_prices,
        trigger="interval",
        minutes=PRICE_FETCH_INTERVAL_MIN,
        id="price_fetch",
        name="Auto-fetch gold prices",
    )

    scheduler.add_job(
        _check_alerts,
        trigger="interval",
        minutes=PRICE_FETCH_INTERVAL_MIN,
        args=[app],
        id="alert_check",
        name="Check price alerts",
    )

    scheduler.start()
    logger.info(f"⏰ Scheduler started — every {PRICE_FETCH_INTERVAL_MIN} min")


async def _fetch_and_save_prices() -> None:
    from services.price_fetcher import fetch_all_prices
    from services.notion_client import save_price

    logger.info("📡 Fetching gold prices...")
    prices = await fetch_all_prices()
    for gold_type, data in prices.items():
        await save_price(gold_type, data["buy"], data["sell"], data["source"])
        logger.info(f"  ✅ {gold_type}: buy={data['buy']}k sell={data['sell']}k")


async def _check_alerts(app: Application) -> None:
    from services.notion_client import get_active_alerts, get_latest_prices, deactivate_alert

    prices  = await get_latest_prices()
    alerts  = await get_active_alerts()

    for alert in alerts:
        gt = alert["gold_type"]
        if gt not in prices:
            continue

        current_sell = prices[gt]["sell"]
        target       = alert["target_price"]
        atype        = alert["alert_type"]   # "ABOVE" | "BELOW"

        triggered = (atype == "ABOVE" and current_sell >= target) or \
                    (atype == "BELOW" and current_sell <= target)

        if triggered:
            await deactivate_alert(alert["page_id"])
            direction = "vượt" if atype == "ABOVE" else "xuống dưới"
            msg = (
                f"🔔 *PRICE ALERT*\n\n"
                f"Vàng *{gt}* đã {direction} mốc *{target:,}k/chỉ*!\n"
                f"Giá bán hiện tại: *{current_sell:,}k/chỉ*"
            )
            # Gửi tới tất cả chat đang có alert — cần lưu chat_id trong alert
            # Hiện tại log ra console, mở rộng sau
            logger.info(f"🔔 Alert triggered: {msg}")
