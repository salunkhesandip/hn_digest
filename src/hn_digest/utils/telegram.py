"""Telegram utilities for delivering HN digest audio."""

import datetime
import os

from telegram import Bot

from hn_digest.config import logger


async def send_digest_to_telegram(
    audio_path: str | None = None,
    thematic_overview: str | None = None,
) -> str:
    """Send an MP3 digest to Telegram; never send digest text."""
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()

    if not bot_token or not chat_id:
        return "skipped: TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID not set"
    if not audio_path or not os.path.exists(audio_path):
        return "skipped: no audio file available"

    day_date = datetime.datetime.now().strftime("%A, %d %B %Y")
    caption = thematic_overview or f"HN tech digest for {day_date}"

    try:
        bot = Bot(token=bot_token)
        with open(audio_path, "rb") as audio_file:
            await bot.send_audio(
                chat_id=chat_id,
                audio=audio_file,
                title=f"HN Tech Digest ({day_date})",
                caption=caption[:1024],
            )
        logger.info("Telegram digest audio sent to chat %s", chat_id)
        return "sent"
    except Exception as exc:
        logger.error("Telegram send failed: %s", exc)
        return f"failed: {exc}"
