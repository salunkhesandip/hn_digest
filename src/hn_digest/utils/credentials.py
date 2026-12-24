"""Credential helpers for HN Digest."""

import os


def get_google_api_key() -> str:
    """Return the Google Gemini API key from the environment.

    Raises:
        ValueError: If GOOGLE_API_KEY is not set.
    """
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise ValueError("Please set GOOGLE_API_KEY environment variable.")
    return api_key
