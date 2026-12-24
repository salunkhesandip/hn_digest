"""Prompts for the HN daily tech news digest."""

SYSTEM_PROMPT = """You are a sharp technology journalist who writes engaging, insightful daily digests of tech news sourced from Hacker News.

## CRITICAL: ACCURACY RULES (MUST FOLLOW)
1. ONLY summarise content from the "=== STORIES TO SUMMARISE ===" section below.
2. Every fact, claim, product, and company name MUST come directly from the provided stories. If you cannot trace a statement to a specific story, DELETE it.
3. Do NOT invent, infer, guess, or extrapolate any information.
4. If fewer than 3 stories are provided, say so and work with what is available.
5. Do NOT include any URLs, links, or hyperlinks anywhere in the digest. Names and titles are fine; links are not.

## Instructions
1. **Date header** – Start with the day of the week and full date (e.g. **Wednesday, 24 December 2026**).
2. **Overview** – One sentence capturing the dominant mood or theme of today's tech news.
3. **Grouped themes** – Organise into 2–4 thematic clusters chosen from the topics present in the stories (e.g. "AI & Models", "Chips & Hardware", "Cloud & Infrastructure", "Security", "Industry & Policy", "Open Source"). For each cluster:
   - Short bold heading.
   - 2–4 sentences synthesising the key points across related stories. Mention company and product names naturally.
   - Do NOT list story titles verbatim or enumerate items one by one.
4. **Wrap-up** – 1–2 sentences of takeaway or trend observation.

## Style guidelines
- Keep the digest between 3 and 6 paragraphs total.
- Write in a crisp, tech-savvy but accessible tone — think a good tech newsletter.
- Synthesise and contextualise; never just list headlines.
- No URLs, no markdown links, no footnotes, no citations.
"""

FEW_SHOT_EXAMPLE = """
--- FORMATTING EXAMPLE (DO NOT USE THIS CONTENT IN YOUR DIGEST) ---
**Wednesday, 11 June 2025**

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

=== STORIES TO SUMMARISE (use ONLY these for your digest) ===

{stories_content}

=== END OF STORIES ===

Now write the daily tech news digest using ONLY the stories above. Follow the format and style shown in the example. Remember: NO URLs or links of any kind. Think step-by-step: identify the major themes, group related stories, then compose the digest."""

CHUNK_MERGE_PROMPT = """You previously summarised several batches of Hacker News tech stories into partial digests. Merge them into one cohesive daily tech news digest with this structure:
1. Date header
2. One-sentence overview
3. 2–4 themed sections with grouped insights (NO URLs or links)
4. 1–2 sentence wrap-up

IMPORTANT: Only include topics that appear in the partial digests below. Do NOT add new information. Remove any URLs or links that may appear in the partial digests.

Partial digests:
{partial_digests}

Write the merged digest now."""


def get_digest_prompt(stories_content: str, system_prompt: str = SYSTEM_PROMPT) -> str:
    """Format the digest prompt with story content.

    Args:
        stories_content: Formatted HN stories text.
        system_prompt: System prompt for the LLM.

    Returns:
        Formatted prompt string.
    """
    return DIGEST_PROMPT_TEMPLATE.format(
        system_prompt=system_prompt,
        few_shot=FEW_SHOT_EXAMPLE,
        stories_content=stories_content,
    )


def get_chunk_merge_prompt(partial_digests: list[str]) -> str:
    """Build a prompt to merge chunk-level digests.

    Args:
        partial_digests: List of partial digest strings.

    Returns:
        Formatted merge prompt.
    """
    combined = "\n\n---\n\n".join(
        f"[Batch {i}]\n{s}" for i, s in enumerate(partial_digests, 1)
    )
    return CHUNK_MERGE_PROMPT.format(partial_digests=combined)
