"""Hacker News story fetcher using the Algolia HN Search API.

The Algolia API is preferred over the Firebase API for time-bounded queries
because it supports server-side time filtering and returns full story data
in a single paginated request — no per-item HTTP calls required.

API reference: https://hn.algolia.com/api
"""

import math
import os
import re
import time as _time

import httpx

from hn_digest.config import (
    AI_KEYWORDS,
    DEFAULT_AI_STORY_LIMIT,
    DEFAULT_HN_HOURS,
    DEFAULT_MIN_SCORE,
    DEFAULT_STORY_LIMIT,
    HN_ALGOLIA_URL,
    HN_TIMEOUT,
    logger,
)

# Compile once at import time — matching 70+ patterns against 1000 stories
# would otherwise compile the same regex on every (story × keyword) pair.
_KEYWORD_PATTERNS: tuple[re.Pattern, ...] = tuple(
    re.compile(rf"(?<![a-z0-9]){re.escape(kw)}(?![a-z0-9])")
    for kw in AI_KEYWORDS
)


def _algolia_to_story(hit: dict) -> dict:
    """Normalise an Algolia hit to the same field names used throughout the agent.

    Algolia → agent mapping:
        objectID      → id
        points        → score
        num_comments  → descendants
        author        → by
        created_at_i  → time
    """
    return {
        "id": int(hit.get("objectID") or hit.get("story_id") or 0),
        "type": "story",
        "title": hit.get("title", ""),
        "url": hit.get("url", ""),
        "score": hit.get("points") or 0,
        "descendants": hit.get("num_comments") or 0,
        "by": hit.get("author", ""),
        "time": hit.get("created_at_i", 0),
    }


async def fetch_hn_stories(feed: str = "top") -> list[dict]:
    """Fetch recent HN stories via the Algolia search-by-date API.

    Uses server-side time filtering (``created_at_i > cutoff``) so only
    stories published within the configured lookback window are returned.
    The ``feed`` parameter is kept for interface compatibility but Algolia
    does not distinguish top/best; stories are sorted by recency and then
    ranked by score locally inside ``filter_ai_stories``.

    Args:
        feed: "top" or "best" (retained for CLI compatibility; has no effect
              on the Algolia query).

    Returns:
        List of normalised story dicts.
    """
    story_limit = int(os.getenv("HN_STORY_LIMIT", str(DEFAULT_STORY_LIMIT)))
    hours = int(os.getenv("HN_HOURS", str(DEFAULT_HN_HOURS)))
    cutoff = int(_time.time()) - hours * 3600

    # Algolia returns up to 1000 results per page. The default limit is one
    # full page; pagination is retained for configured larger limits.
    hits_per_page = min(story_limit, 1000)
    pages_needed = math.ceil(story_limit / hits_per_page)

    params = {
        "tags": "story",
        "numericFilters": f"created_at_i>{cutoff}",
        "hitsPerPage": hits_per_page,
    }

    stories: list[dict] = []
    async with httpx.AsyncClient() as client:
        for page in range(pages_needed):
            params["page"] = page
            resp = await client.get(HN_ALGOLIA_URL, params=params, timeout=HN_TIMEOUT)
            resp.raise_for_status()
            data = resp.json()
            hits = data.get("hits", [])
            stories.extend(_algolia_to_story(h) for h in hits)
            # Stop early if Algolia has no more pages
            if page >= data.get("nbPages", 1) - 1:
                break

    logger.info(
        "fetch_hn_stories: %d stories via Algolia (last %dh, cutoff=%d)",
        len(stories), hours, cutoff,
    )
    return stories[:story_limit]


def is_ai_related(story: dict) -> bool:
    """Return True if the story title or URL contains a tech/AI keyword."""
    text = " ".join(filter(None, [story.get("title", ""), story.get("url", "")])).lower()
    return any(pattern.search(text) for pattern in _KEYWORD_PATTERNS)


def filter_ai_stories(stories: list[dict]) -> list[dict]:
    """Filter to tech/AI stories above the score threshold, ranked by score.

    Args:
        stories: Raw story dicts from ``fetch_hn_stories``.

    Returns:
        Up to ``HN_AI_STORY_LIMIT`` stories sorted by score descending.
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
        "filter_ai_stories: %d tech/AI stories retained (min_score=%d, limit=%d)",
        len(result), min_score, ai_limit,
    )
    return result


def format_stories_for_llm(stories: list[dict]) -> str:
    """Render story list as a compact text block for the LLM.

    URLs are intentionally omitted — the digest should contain only prose.

    Args:
        stories: Filtered HN story dicts.

    Returns:
        Formatted multi-line string.
    """
    lines: list[str] = []
    for i, s in enumerate(stories, 1):
        title = s.get("title", "(no title)")
        score = s.get("score", 0)
        comments = s.get("descendants", 0)
        author = s.get("by", "unknown")
        lines.append(
            f"{i}. {title}\n"
            f"   Score: {score} | Comments: {comments} | By: {author}\n"
            + "-" * 60
        )
    return "\n".join(lines)

