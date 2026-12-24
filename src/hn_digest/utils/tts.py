"""Text-to-speech utilities for HN tech digests."""

import os
import tempfile

import edge_tts

DEFAULT_TTS_VOICE = "en-US-AriaNeural"


async def generate_digest_audio(
    summary: str, output_path: str | None = None
) -> str:
    """Convert a digest to MP3 audio and return its path."""
    voice = (os.getenv("EDGE_TTS_VOICE") or "").strip() or DEFAULT_TTS_VOICE

    if output_path is None:
        file_descriptor, output_path = tempfile.mkstemp(
            suffix=".mp3", prefix="hn_digest_"
        )
        os.close(file_descriptor)

    communicate = edge_tts.Communicate(summary, voice)
    await communicate.save(output_path)
    return output_path
