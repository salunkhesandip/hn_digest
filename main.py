"""Main entry point for the HN daily AI digest agent."""

import asyncio
import argparse
import time
import logging

from dotenv import load_dotenv

load_dotenv()

logging.getLogger("httpx").setLevel(logging.WARNING)

from hn_digest.config import logger
from hn_digest.agent import run_digest_agent

logger.info("Program started at %s", time.strftime('%Y-%m-%d %H:%M:%S'))


async def main(feed: str = "top") -> None:
    """Run the HN AI digest agent.

    Args:
        feed: HN feed to use – "top" or "best".
    """
    logger.info("Fetching recent HN tech stories (feed argument: %s)...", feed)

    result = await run_digest_agent(feed=feed)

    if result["error"]:
        logger.error("Error: %s", result["error"])
    else:
        logger.info("Selected %d tech stories from HN", result["story_count"])
        logger.info("GENERATED DIGEST:\n%s", result["summary"])

        if result.get("email_status"):
            logger.info("Email status: %s", result["email_status"])
        if result.get("telegram_status"):
            logger.info("Telegram status: %s", result["telegram_status"])
        if result.get("tts_status"):
            logger.info("TTS status: %s", result["tts_status"])
        if result.get("audio_path"):
            logger.info("Audio file: %s", result["audio_path"])

    logger.info("Program ended at %s", time.strftime('%Y-%m-%d %H:%M:%S'))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Daily AI news digest from Hacker News")
    parser.add_argument(
        "--feed",
        type=str,
        choices=["top", "best"],
        default="top",
        help="HN feed to use: 'top' (default) or 'best'",
    )
    args = parser.parse_args()
    asyncio.run(main(feed=args.feed))
