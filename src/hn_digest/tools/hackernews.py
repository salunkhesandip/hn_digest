"""Hacker News API client."""

import asyncio
import os
from typing import Optional

import httpx

from hn_digest.config import (
    AI_KEYWORDS,
    DEFAULT_AI_STORY_LIMIT,
    DEFAULT_MIN_SCORE,
    DEFAULT_STORY_LIMIT,
    HN_BEST_STORIES_URL,
    HN_FETCH_CONCURRENCY,
    HN_ITEM_URL,
    HN_TIMEOUT,
    HN_TOP_STORIES_URL,
    logger,
)


async def _fetch_item(
    client: httpx.AsyncClient, item_id: int, semaphore: asyncio.Semaphore
) -> Optional[dict]:
    """Fetch a single HN item by ID, returning None on error."""
    url = HN_ITEM_URL.format(item_id=item_id)
    async with semaphore:
        try:
            resp = await client.get(url, timeout=HN_TIMEOUT)
            resp.raise_for_status()
            return resp.json()
        except Exception as exc:
            logger.debug("Failed to fetch item %d: %s", item_id, exc)
            return None


async def fetch_hn_stories(feed: str = "top") -> list[dict]:
    """Fetch stories from the HN top or best list.

    Args:
        feed: "top" or "best".

    Returns:
        List of story dicts (type == "story", not deleted/dead).
    """
    story_limit = int(os.getenv("HN_STORY_LIMIT", str(DEFAULT_STORY_LIMIT)))
    list_url = HN_BEST_STORIES_URL if feed == "best" else HN_TOP_STORIES_URL

    async with httpx.AsyncClient() as client:
        resp = await client.get(list_url, timeout=HN_TIMEOUT)
        resp.raise_for_status()
        story_ids: list[int] = resp.json()[:story_limit]
        logger.info("Fetched %d story IDs from HN (%s)", len(story_ids), feed)

        semaphore = asyncio.Semaphore(HN_FETCH_CONCURRENCY)
        tasks = [_fetch_item(client, sid, semaphore) for sid in story_ids]
        items = await asyncio.gather(*tasks)

    stories = [
        item
        for item in items
        if item
        and item.get("type") == "story"
        and not item.get("deleted")
        and not item.get("dead")
    ]
    logger.info("Received %d valid stories", len(stories))
    return stories


def is_ai_related(story: dict) -> bool:
    """Return True if the story title or URL contains an AI keyword."""
    text = " ".join(filter(None, [story.get("title", ""), story.get("url", "")])).lower()
    return any(kw in text for kw in AI_KEYWORDS)


def filter_ai_stories(stories: list[dict]) -> list[dict]:
    """Filter and rank stories to AI-related ones above the score threshold.

    Args:
        stories: Raw HN story dicts.

    Returns:
        Up to HN_AI_STORY_LIMIT stories sorted by score descending.
    """
    min_score = int(os.getenv("HN_MIN_SCORE", str(DEFAULT_MIN_SCORE)))
    ai_limit = int(os.getenv("HN_AI_STORY_LIMIT", str(DEFAULT_AI_STORY_LIMIT)))

    filtered = [
        s for s in stories
        if is_ai_related(s) and (s.get("score") or 0) >= min_score
    ]
    filtered.sort(key=lambda s: s.get("score") or 0, reverse=True)
    result = filtered[:ai_limit]
    logger.info(
        "Filtered to %d AI stories (min_score=%d, limit=%d)",
        len(result), min_score, ai_limit,
    )
    return result


def format_stories_for_llm(stories: list[dict]) -> str:
    """Render story list as a compact text block for the LLM.

    Args:
        stories: Filtered HN story dicts.

    Returns:
        Formatted multi-line string.
    """
    lines: list[str] = []
    for i, s in enumerate(stories, 1):
        title = s.get("title", "(no title)")
        url = s.get("url", f"https://news.ycombinator.com/item?id={s['id']}")
        score = s.get("score", 0)
        comments = s.get("descendants", 0)
        author = s.get("by", "unknown")
        lines.append(
            f"{i}. [{title}]({url})\n"
            f"   Score: {score} | Comments: {comments} | By: {author}\n"
            f"   HN: https://news.ycombinator.com/item?id={s['id']}\n"
            + "-" * 60
        )
    return "\n".join(lines)
