"""Telegram utilities for delivering HN digests."""

import datetime
import os

from telegram import Bot

from hn_digest.config import logger

TELEGRAM_MESSAGE_LIMIT = 4000


def _split_message(text: str, limit: int = TELEGRAM_MESSAGE_LIMIT) -> list[str]:
    """Split a digest into Telegram-safe chunks without cutting paragraphs."""
    chunks: list[str] = []
    current = ""

    for paragraph in text.split("\n\n"):
        candidate = f"{current}\n\n{paragraph}".strip() if current else paragraph
        if len(candidate) <= limit:
            current = candidate
            continue

        if current:
            chunks.append(current)
            current = ""

        while len(paragraph) > limit:
            split_at = paragraph.rfind(" ", 0, limit)
            if split_at <= 0:
                split_at = limit
            chunks.append(paragraph[:split_at].strip())
            paragraph = paragraph[split_at:].strip()
        current = paragraph

    if current:
        chunks.append(current)
    return chunks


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
    text = f"HN Tech Digest - {day_date}\n\n{summary}"
    chunks = _split_message(text)

    try:
        bot = Bot(token=bot_token)
        for index, chunk in enumerate(chunks, 1):
            await bot.send_message(chat_id=chat_id, text=chunk)
            logger.info(
                "Telegram digest part %d/%d sent to chat %s",
                index,
                len(chunks),
                chat_id,
            )
        return "sent"
    except Exception as exc:
        logger.error("Telegram send failed: %s", exc)
        return f"failed: {exc}"
