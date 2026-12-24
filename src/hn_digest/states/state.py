"""Agent state definitions for HN Digest."""

from typing import Optional
from pydantic import BaseModel, Field


class HNDigestState(BaseModel):
    """State for the HN daily AI digest agent."""

    feed: str = "top"
    """HN feed type: 'top' or 'best'."""

    stories: list[dict] = Field(default_factory=list)
    """Raw story dicts fetched from HN."""

    ai_stories: list[dict] = Field(default_factory=list)
    """Stories filtered for IT-sector relevance."""

    ai_story_count: int = 0
    """Number of stories selected before the raw story state is pruned."""

    raw_digest_text: Optional[str] = None
    """Formatted text of selected tech stories for the LLM."""

    summary: Optional[str] = None
    """Generated digest summary."""

    error: Optional[str] = None
    """Error message if any step fails."""
