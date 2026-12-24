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
    """Stories filtered to AI-related content."""

    raw_digest_text: Optional[str] = None
    """Formatted text of AI stories for the LLM."""

    summary: Optional[str] = None
    """Generated digest summary."""

    error: Optional[str] = None
    """Error message if any step fails."""
