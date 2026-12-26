"""LangGraph agent for HN daily AI digest."""

import asyncio
from datetime import datetime
import os
from typing import Any, Dict, Optional

from langchain_core.messages import HumanMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, StateGraph

from hn_digest.config import (
    CHUNK_SIZE,
    DEFAULT_LLM_MODEL,
    DEFAULT_TEMPERATURE,
    LLM_FALLBACK_MODELS,
    LLM_TIMEOUT,
    logger,
)
from hn_digest.prompts import (
    ensure_digest_header,
    get_chunk_merge_prompt,
    get_digest_prompt,
)
from hn_digest.states import HNDigestState
from hn_digest.tools import fetch_hn_stories, filter_ai_stories, format_stories_for_llm
from hn_digest.utils import (
    generate_digest_audio,
    get_google_api_key,
    send_digest_email,
    send_digest_to_telegram,
)

# ── Response keys ─────────────────────────────────────────────────────────
RESP_STORY_COUNT = "story_count"
RESP_SUMMARY = "summary"
RESP_ERROR = "error"
RESP_AUDIO_PATH = "audio_path"
RESP_TTS_STATUS = "tts_status"
RESP_EMAIL_STATUS = "email_status"
RESP_TELEGRAM_STATUS = "telegram_status"

# ── LLM singleton ─────────────────────────────────────────────────────────
_llm_instances: dict[str, ChatGoogleGenerativeAI] = {}


def _get_llm(model: str | None = None) -> ChatGoogleGenerativeAI:
    """Return a cached LLM instance for the requested model."""
    selected = model or os.getenv("LLM_MODEL", "").strip() or DEFAULT_LLM_MODEL
    if selected not in _llm_instances:
        api_key = get_google_api_key()
        temperature = float(os.getenv("LLM_TEMPERATURE", str(DEFAULT_TEMPERATURE)))
        logger.info("Using LLM model: %s", selected)
        _llm_instances[selected] = ChatGoogleGenerativeAI(
            model=selected,
            temperature=temperature,
            google_api_key=api_key,
            max_retries=1,
        )
    return _llm_instances[selected]


_RETRYABLE_CODES = ("503", "429", "UNAVAILABLE", "rate limit", "quota")


def _is_retryable(exc: BaseException) -> bool:
    if isinstance(exc, (asyncio.TimeoutError, TimeoutError)):
        return True
    msg = str(exc).lower()
    return any(code.lower() in msg for code in _RETRYABLE_CODES)


async def _invoke_llm(messages: list[HumanMessage]) -> Any:
    """Invoke primary model with automatic fallback on capacity/availability errors."""
    configured_primary = os.getenv("LLM_MODEL", "").strip() or DEFAULT_LLM_MODEL
    configured_fallbacks = [
        m.strip()
        for m in os.getenv("LLM_FALLBACK_MODELS", "").split(",")
        if m.strip()
    ]
    models = list(dict.fromkeys([configured_primary] + (configured_fallbacks or list(LLM_FALLBACK_MODELS))))

    last_error: Exception | None = None
    for idx, model in enumerate(models):
        try:
            llm = _get_llm(model)
            return await asyncio.wait_for(llm.ainvoke(messages), timeout=LLM_TIMEOUT)
        except Exception as exc:
            if isinstance(exc, (asyncio.TimeoutError, TimeoutError)) and not str(exc):
                exc = TimeoutError(f"LLM request timed out after {LLM_TIMEOUT}s")
            last_error = exc
            msg = str(exc).lower()
            is_availability = _is_retryable(exc) or "not_found" in msg or "404" in msg
            if not is_availability:
                raise exc
            if idx == len(models) - 1:
                raise exc
            logger.warning("_invoke_llm: model %s failed (%s). Falling back to %s...", model, exc, models[idx + 1])
            await asyncio.sleep(2)
    raise last_error or RuntimeError("LLM invocation failed")


# ── Graph nodes ───────────────────────────────────────────────────────────

async def fetch_stories_node(state: HNDigestState) -> HNDigestState:
    """Fetch top/best stories from Hacker News."""
    try:
        state.stories = await fetch_hn_stories(feed=state.feed)
        logger.info("fetch_stories_node: %d stories fetched", len(state.stories))
        return state
    except Exception as exc:
        logger.error("fetch_stories_node failed: %s", exc)
        state.error = f"Failed to fetch HN stories: {exc}"
        return state


def filter_stories_node(state: HNDigestState) -> HNDigestState:
    """Filter stories to IT-sector technology content."""
    try:
        state.ai_stories = filter_ai_stories(state.stories)
        state.ai_story_count = len(state.ai_stories)
        state.stories = []  # prune raw stories from state
        logger.info("filter_stories_node: %d tech stories retained", len(state.ai_stories))
        if not state.ai_stories:
            state.error = "No relevant tech stories found above the score threshold."
        return state
    except Exception as exc:
        logger.error("filter_stories_node failed: %s", exc)
        state.error = f"Failed to filter stories: {exc}"
        return state


def format_stories_node(state: HNDigestState) -> HNDigestState:
    """Format selected tech stories for LLM processing."""
    try:
        state.raw_digest_text = format_stories_for_llm(state.ai_stories)
        state.ai_stories = []  # prune from state
        logger.info("format_stories_node: formatted text length = %d chars", len(state.raw_digest_text))
        return state
    except Exception as exc:
        logger.error("format_stories_node failed: %s", exc)
        state.error = f"Failed to format stories: {exc}"
        return state


async def generate_digest_node(state: HNDigestState) -> HNDigestState:
    """Generate the AI news digest using the LLM.

    For large story sets, splits into chunks, summarises each in parallel,
    then merges into a single digest.
    """
    try:
        if not state.raw_digest_text:
            state.error = "No story content to digest."
            return state

        lines = state.raw_digest_text.split("\n")
        # Story blocks are separated by the dashed separator line
        blocks: list[str] = []
        current: list[str] = []
        for line in lines:
            current.append(line)
            if line.startswith("-" * 10):
                blocks.append("\n".join(current))
                current = []
        if current:
            blocks.append("\n".join(current))

        digest_date = datetime.now()

        if len(blocks) <= CHUNK_SIZE:
            prompt = get_digest_prompt(
                state.raw_digest_text,
                digest_date=digest_date,
            )
            response = await _invoke_llm([HumanMessage(content=prompt)])
            state.summary = ensure_digest_header(
                _normalize(response.content),
                digest_date,
            )
        else:
            logger.info("Large story set (%d blocks) – chunking into batches of %d", len(blocks), CHUNK_SIZE)
            chunk_prompts = [
                get_digest_prompt(
                    "\n".join(blocks[start: start + CHUNK_SIZE]),
                    digest_date=digest_date,
                )
                for start in range(0, len(blocks), CHUNK_SIZE)
            ]
            chunk_responses = await asyncio.gather(
                *[_invoke_llm([HumanMessage(content=p)]) for p in chunk_prompts]
            )
            partial = [_normalize(r.content) for r in chunk_responses]
            merged = await _invoke_llm(
                [HumanMessage(
                    content=get_chunk_merge_prompt(partial, digest_date=digest_date)
                )]
            )
            state.summary = ensure_digest_header(
                _normalize(merged.content),
                digest_date,
            )

        state.raw_digest_text = None  # prune from state
        logger.info("generate_digest_node: digest generated (%d chars)", len(state.summary))
        return state
    except Exception as exc:
        logger.error("generate_digest_node failed: %s", exc)
        state.error = f"Failed to generate digest: {exc}"
        return state


def error_handler_node(state: HNDigestState) -> HNDigestState:
    """Log the pipeline error and pass state through."""
    logger.error("Pipeline error: %s", state.error)
    return state


# ── Routing ───────────────────────────────────────────────────────────────

def should_continue(state: HNDigestState) -> str:
    """Route to error handler if something went wrong, otherwise continue."""
    return "error_handler" if state.error else "filter_stories"


def should_format(state: HNDigestState) -> str:
    return "error_handler" if state.error else "format_stories"


def should_generate(state: HNDigestState) -> str:
    return "error_handler" if state.error else "generate_digest"


# ── Graph construction ────────────────────────────────────────────────────

def create_agent_graph() -> StateGraph:
    """Build and compile the HN digest LangGraph workflow."""
    graph = StateGraph(HNDigestState)

    graph.add_node("fetch_stories", fetch_stories_node)
    graph.add_node("filter_stories", filter_stories_node)
    graph.add_node("format_stories", format_stories_node)
    graph.add_node("generate_digest", generate_digest_node)
    graph.add_node("error_handler", error_handler_node)

    graph.set_entry_point("fetch_stories")
    graph.add_conditional_edges("fetch_stories", should_continue)
    graph.add_conditional_edges("filter_stories", should_format)
    graph.add_conditional_edges("format_stories", should_generate)
    graph.add_edge("generate_digest", END)
    graph.add_edge("error_handler", END)

    return graph.compile()


# ── Entry point ───────────────────────────────────────────────────────────

_compiled_agent: Any = None


def _get_agent() -> Any:
    """Return the compiled agent graph, building it once per process."""
    global _compiled_agent
    if _compiled_agent is None:
        _compiled_agent = create_agent_graph()
    return _compiled_agent


async def run_digest_agent(feed: str = "top") -> Dict[str, Any]:
    """Run the HN AI digest agent and optionally deliver notifications.

    Args:
        feed: "top" or "best" HN feed.

    Returns:
        dict with keys: story_count, summary, error, email_status, telegram_status.
    """
    agent = _get_agent()
    initial_state = HNDigestState(feed=feed)
    result = await agent.ainvoke(initial_state)
    logger.info("Agent graph execution completed")

    response = _build_response(result)

    if response.get(RESP_SUMMARY) and not response.get(RESP_ERROR):
        audio_path, tts_error = await _safe_tts(response[RESP_SUMMARY])
        response[RESP_AUDIO_PATH] = audio_path
        response[RESP_TTS_STATUS] = (
            f"failed: {tts_error}" if tts_error else "generated"
        )

        response[RESP_EMAIL_STATUS], response[RESP_TELEGRAM_STATUS] = await asyncio.gather(
            _safe_email(response[RESP_SUMMARY]),
            _safe_telegram(response[RESP_SUMMARY], audio_path, tts_error),
        )

        if audio_path and os.path.exists(audio_path):
            try:
                os.unlink(audio_path)
            except OSError as exc:
                logger.warning("Failed to remove temp audio file %s: %s", audio_path, exc)

    return response


async def _safe_tts(summary: str) -> tuple[Optional[str], Optional[str]]:
    """Generate TTS audio, returning the path and an optional error."""
    try:
        return await generate_digest_audio(summary), None
    except Exception as exc:
        logger.error("TTS generation failed: %s", exc)
        return None, str(exc)


async def _safe_email(summary: str) -> str:
    """Send email digest, returning a status string instead of raising."""
    try:
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, send_digest_email, summary)
    except Exception as exc:
        logger.error("Email send failed: %s", exc)
        return f"failed: {exc}"


async def _safe_telegram(
    summary: str,
    audio_path: Optional[str],
    tts_error: Optional[str] = None,
) -> str:
    """Send the Telegram audio digest, returning a status string."""
    try:
        if tts_error or not audio_path:
            return f"skipped: audio generation failed: {tts_error or 'no audio path'}"
        return await send_digest_to_telegram(
            audio_path,
            _extract_thematic_overview(summary),
        )
    except Exception as exc:
        logger.error("Telegram send failed: %s", exc)
        return f"failed: {exc}"


def _extract_thematic_overview(summary: str) -> Optional[str]:
    """Return the first prose line after the date header."""
    for line in _normalize(summary).splitlines():
        text = line.strip()
        if text and not text.startswith(("**", "#")):
            return text
    return None


def _normalize(value: Any) -> str:
    """Flatten LLM response payload to a plain string."""
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return "\n".join(_normalize(item) for item in value if item)
    if isinstance(value, dict):
        for key in ("text", "content", "summary"):
            if key in value:
                return _normalize(value[key])
        return str(value)
    return str(value)


def _build_response(result: Any) -> Dict[str, Any]:
    """Build a uniform response dict from the agent result."""
    if isinstance(result, dict):
        summary = _normalize(result.get("summary"))
        return {
            RESP_STORY_COUNT: result.get("ai_story_count", 0),
            RESP_SUMMARY: summary,
            RESP_ERROR: result.get("error"),
        }
    return {
        RESP_STORY_COUNT: result.ai_story_count,
        RESP_SUMMARY: _normalize(result.summary),
        RESP_ERROR: result.error,
    }
