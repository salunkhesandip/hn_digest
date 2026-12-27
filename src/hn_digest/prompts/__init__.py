"""Prompts package."""

from hn_digest.prompts.digest_prompt import (
    ensure_digest_header,
    get_chunk_merge_prompt,
    get_digest_prompt,
)

__all__ = ["get_digest_prompt", "get_chunk_merge_prompt", "ensure_digest_header"]
