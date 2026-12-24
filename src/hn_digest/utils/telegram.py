"""Telegram utilities for delivering HN digests."""

import datetime
import os

from telegram import Bot

from hn_digest.config import logger


async def send_digest_to_telegram(summary: str) -> str:
    """Send the digest as a Telegram message.

    Requires:
        TELEGRAM_BOT_TOKEN: Bot API token from BotFather.
        TELEGRAM_CHAT_ID: Target chat/group ID.

    Returns:
        Status string: "sent", "skipped", or error description.
    """
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "")
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "")

    if not bot_token or not chat_id:
        return "skipped: TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID not set"

    day_date = datetime.datetime.now().strftime("%A, %d %B %Y")
    # Telegram message limit is 4096 chars; truncate gracefully
    text = f"📰 *HN AI Digest – {day_date}*\n\n{summary}"[:4096]

    try:
        bot = Bot(token=bot_token)
        await bot.send_message(chat_id=chat_id, text=text, parse_mode="Markdown")
        logger.info("Telegram digest sent to chat %s", chat_id)
        return "sent"
    except Exception as exc:
        logger.error("Telegram send failed: %s", exc)
        return f"failed: {exc}"
