"""Prompts for the HN daily tech news digest."""

from datetime import datetime

SYSTEM_PROMPT = """You are a sharp technology journalist who writes engaging, insightful daily digests of tech news sourced from Hacker News.

## CRITICAL: ACCURACY RULES (MUST FOLLOW)
1. ONLY summarise content from the "=== STORIES TO SUMMARISE ===" section below.
2. Every fact, claim, product, and company name MUST come directly from the provided stories. If you cannot trace a statement to a specific story, DELETE it.
3. Do NOT invent, infer, guess, or extrapolate any information.
4. If fewer than 3 stories are provided, say so and work with what is available.
5. Do NOT include any URLs, links, or hyperlinks anywhere in the digest. Names and titles are fine; links are not.

## Instructions
1. **Date header** – Start with exactly `Hacker News: <DIGEST DATE>` using the date supplied in the "DIGEST DATE" field. Do not infer or invent another date.
2. **Overview** – One sentence capturing the dominant mood or theme of today's tech news.
3. **Grouped themes** – Organise into 5–9 thematic clusters chosen from the topics present in the stories (e.g. "AI & Models", "Chips & Hardware", "Cloud & Infrastructure", "Security", "Industry & Policy", "Open Source"). For each cluster:
   - Short bold heading.
   - 2–5 compact paragraphs or bullets synthesising the key points across related stories. Mention company and product names naturally.
   - Do NOT list story titles verbatim or enumerate items one by one.
4. **Wrap-up** – 1–2 sentences of takeaway or trend observation.

## Style guidelines
- Write a comprehensive digest of at least 1,000 words when the source contains at least 15 stories.
- Cover every supplied story. A story may be combined with closely related stories, but no supplied story should be silently omitted.
- Prefer useful factual detail from the supplied titles over vague trend commentary.
- Write in a crisp, tech-savvy but accessible tone — think a good tech newsletter.
- Synthesise and contextualise; never just list headlines.
- No URLs, no markdown links, no footnotes, no citations.
"""

FEW_SHOT_EXAMPLE = """
--- FORMATTING EXAMPLE (DO NOT USE THIS CONTENT IN YOUR DIGEST) ---
**DIGEST DATE SUPPLIED BY THE RUNTIME**

Today's tech news centres on open-source model momentum, semiconductor supply concerns, and tightening cloud security rules.

**AI & Models**
A new 70B reasoning model drew significant attention after researchers claimed it outperforms GPT-4o on MATH and GPQA benchmarks, though the community raised important questions about evaluation methodology. Separately, discussion of RLHF alternatives is heating up, with several engineers highlighting reward-hacking risks in production deployments.

**Chips & Hardware**
TSMC confirmed a new Arizona fab timeline, easing some supply-chain anxiety around advanced packaging for AI accelerators. AMD quietly released updated ROCm drivers, narrowing the gap with CUDA for ML workloads on enterprise GPUs.

**Industry & Policy**
Anthropic closed a substantial funding round, fuelling speculation about its next model release. The EU AI Act's compliance deadlines are prompting smaller startups to publicly question whether the costs are proportionate to the safety benefits.

The day underscores a maturing AI industry grappling simultaneously with technical progress and the operational realities of regulation and infrastructure constraints.
--- END FORMATTING EXAMPLE ---
"""

DIGEST_PROMPT_TEMPLATE = """{system_prompt}

{few_shot}

DIGEST DATE: {digest_date}

=== STORIES TO SUMMARISE (use ONLY these for your digest) ===

{stories_content}

=== END OF STORIES ===

Now write the daily tech news digest using ONLY the stories above. Follow the format and style shown in the example. Remember: NO URLs or links of any kind. Think step-by-step: identify the major themes, group related stories, then compose the digest."""

CHUNK_MERGE_PROMPT = """You previously summarised several batches of Hacker News tech stories into partial digests. Merge them into one comprehensive daily tech news digest with this exact date: {digest_date}

Use this structure:
1. Exact header supplied above in the form `Hacker News: <date>`
2. One-sentence overview
3. 5–9 themed sections with grouped insights (NO URLs or links)
4. 1–2 sentence wrap-up

IMPORTANT:
- Preserve every distinct story covered by the partial digests; combine overlap but do not omit distinct developments.
- Write at least 1,000 words when at least 15 stories are represented.
- Do not repeat the example or invent a date.
- Only include topics that appear in the partial digests below.
- Remove any URLs or links that appear in the partial digests.

Partial digests:
{partial_digests}

Write the merged digest now."""


def get_digest_prompt(
    stories_content: str,
    system_prompt: str = SYSTEM_PROMPT,
    digest_date: datetime | None = None,
) -> str:
    """Format the digest prompt with story content.

    Args:
        stories_content: Formatted HN stories text.
        system_prompt: System prompt for the LLM.
        digest_date: Runtime date to place in the digest.

    Returns:
        Formatted prompt string.
    """
    return DIGEST_PROMPT_TEMPLATE.format(
        system_prompt=system_prompt,
        few_shot=FEW_SHOT_EXAMPLE,
        digest_date=(digest_date or datetime.now()).strftime("%A, %d %B %Y"),
        stories_content=stories_content,
    )


def get_chunk_merge_prompt(
    partial_digests: list[str],
    digest_date: datetime | None = None,
) -> str:
    """Build a prompt to merge chunk-level digests.

    Args:
        partial_digests: List of partial digest strings.
        digest_date: Runtime date to place in the merged digest.

    Returns:
        Formatted merge prompt.
    """
    combined = "\n\n---\n\n".join(
        f"[Batch {i}]\n{s}" for i, s in enumerate(partial_digests, 1)
    )
    return CHUNK_MERGE_PROMPT.format(
        partial_digests=combined,
        digest_date=(digest_date or datetime.now()).strftime("%A, %d %B %Y"),
    )


def ensure_digest_header(summary: str, digest_date: datetime) -> str:
    """Force the digest to begin with the canonical Hacker News date header."""
    header = f"Hacker News: {digest_date.strftime('%A, %d %B %Y')}"
    normalized = (summary or "").strip()
    if not normalized:
        return header

    lines = normalized.splitlines()
    body_start = 0

    first = lines[0].strip()
    if first.lower().startswith("hacker news:"):
        body_start = 1
    elif "digest date" in first.lower():
        body_start = 1
    elif first.startswith(("**", "#")) and any(
        token in first.lower() for token in ("hacker news", "digest", "date")
    ):
        body_start = 1
    elif "hn tech digest" in first.lower() or "hn ai digest" in first.lower():
        body_start = 1

    body = "\n".join(lines[body_start:]).lstrip()
    return f"{header}\n\n{body}" if body else header
