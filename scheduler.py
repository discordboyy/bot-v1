
import os
import logging

from dotenv import load_dotenv
from telegram.ext import Application
from datetime import time
from zoneinfo import ZoneInfo

from handlers.finance import send_finance_update
from handlers.sponsors import sponsors_handler, send_sponsors_update
from handlers.forex_news import send_forex_news, forex_news_handler

load_dotenv()

logger = logging.getLogger(__name__)

CHANNEL_ID = int(os.getenv("CHANNEL_ID"))

SHOP_PHOTO_URL = "https://raw.githubusercontent.com/discordboyy/bot-v1/main/assets/makki-v2.png"


# ─────────────────────────────────────────
# SHOP — каждые 14 дней
# ─────────────────────────────────────────

async def send_shop_update(context):
    text = """<b>Makki Shop 🎧</b>

━━━━━━━━━━━━━━

    <b>Digital Services</b>

    Landing Website
    5,000 – 10,000 NOK

    MVP / Prototype
    15,000 – 30,000 NOK

    Web Application
    25,000 – 50,000 NOK

    Technical Support
    300 – 600 NOK / hour

    Consultation
    Free / 200 – 400 NOK

━━━━━━━━━━━━━━

    <b>Rewards Store</b>

    Founder Autograph — $100
    Available soon

    Discord Nitro (1 Month) — 10,000 pts
    Discord Nitro (3 Months) — 25,000 pts
    Makki Merch — 50,000 pts
    Exclusive Digital Art — 15,000 pts
    VIP Community Access — 75,000 pts

━━━━━━━━━━━━━━

    Point system is currently unavailable.
    Rewards will arrive in a future update.

━━━━━━━━━━━━━━

    makki.creative@gmail.com

© 2025–2026 <a href="https://makki.no">Makki</a> — Growth • Creativity • Innovation"""

    try:
        await context.bot.send_photo(
            chat_id=CHANNEL_ID,
            photo=SHOP_PHOTO_URL,
            caption=text,
            parse_mode="HTML"
        )
        logger.info("Shop update sent.")
    except Exception as e:
        logger.error(f"Shop scheduler error: {e}")


# ─────────────────────────────────────────
# РЕГИСТРАЦИЯ ЗАДАЧ
# ─────────────────────────────────────────

def setup_scheduler(app: Application):
    job_queue = app.job_queue

    job_queue.run_repeating(
        send_finance_update,
        interval=3 * 24 * 60 * 60,
        first=10,
        name="finance_update"
    )

    job_queue.run_repeating(
        send_shop_update,
        interval=14 * 24 * 60 * 60,
        first=20,
        name="shop_update"
    )

    job_queue.run_repeating(
        send_sponsors_update,
        interval=7 * 24 * 60 * 60,
        first=30,
        name="sponsors_update"
    )

    job_queue.run_daily(
        send_forex_news,
        time=time(8, 0, tzinfo=ZoneInfo("Europe/Oslo")),
        days=(0, 1, 2, 3, 4),
        name="forex_news_daily",
    )

    logger.info("Scheduler jobs registered.")
