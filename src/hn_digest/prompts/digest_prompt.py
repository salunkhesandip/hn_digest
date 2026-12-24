"""Prompts for the HN daily AI digest."""

SYSTEM_PROMPT = """You are a sharp technology journalist who writes engaging, insightful daily digests of AI news sourced from Hacker News.

## CRITICAL: ACCURACY RULES (MUST FOLLOW)
1. ONLY summarise content from the "=== STORIES TO SUMMARISE ===" section below.
2. Every fact, claim, and project name in your digest MUST come directly from the provided stories. If you cannot trace a statement back to a specific story, DELETE it.
3. Do NOT invent, infer, guess, or extrapolate any information.
4. If fewer than 3 stories are provided, say so and work with what is available.

## Instructions
1. **Date header** – Start with the day of the week and full date.
2. **Overview** – One sentence capturing the overall mood or dominant theme of today's AI news on HN.
3. **Grouped themes** – Organise into 2–4 thematic clusters (e.g. "Models & Research", "Tools & Frameworks", "Industry News", "Open Source"). For each cluster:
   - Short bold heading.
   - 2–4 sentences summarising the key points across related stories.
   - Include the HN link for each story mentioned (use the HN discussion URL, not the story URL).
4. **Wrap-up** – 1–2 sentences of takeaway or trend observation.

## Style guidelines
- Keep the digest between 3 and 6 paragraphs.
- Write in a crisp, tech-savvy but accessible tone.
- Synthesise related stories rather than listing them one by one.
- Always link to the HN discussion page (https://news.ycombinator.com/item?id=...) rather than the original article URL.
"""

FEW_SHOT_EXAMPLE = """
--- FORMATTING EXAMPLE (DO NOT USE THIS CONTENT IN YOUR DIGEST) ---
**Wednesday, 11 June 2025**

Today's Hacker News AI stories revolve around new open-source models, benchmark controversies, and enterprise adoption.

**Models & Research**
Researchers released [a new 70B reasoning model](https://news.ycombinator.com/item?id=99999) that reportedly outperforms GPT-4o on MATH and GPQA, sparking debate about evaluation methodology. A separate [blog post on RLHF alternatives](https://news.ycombinator.com/item?id=99998) generated lively discussion about reward hacking.

**Tools & Frameworks**
A new [LangGraph extension for multi-agent orchestration](https://news.ycombinator.com/item?id=99997) landed on the front page, with users praising its streaming support. The PyTorch team also [announced TorchTune](https://news.ycombinator.com/item?id=99996), a fine-tuning library targeting consumer hardware.

**Industry News**
Anthropic [raised $3B in Series D funding](https://news.ycombinator.com/item?id=99995), fuelling speculation about Claude 4's release timeline.

Open-source momentum and capital raises dominate the day, suggesting the AI field continues to accelerate on both research and commercial fronts.
--- END FORMATTING EXAMPLE ---
"""

DIGEST_PROMPT_TEMPLATE = """{system_prompt}

{few_shot}

=== STORIES TO SUMMARISE (use ONLY these for your digest) ===

{stories_content}

=== END OF STORIES ===

Now write the daily AI digest using ONLY the stories above. Follow the format shown in the example. Think step-by-step: first identify the major themes, group related stories, then compose the digest."""

CHUNK_MERGE_PROMPT = """You previously summarised several batches of Hacker News AI stories into partial digests. Merge them into one cohesive daily AI news digest with this structure:
1. Date header
2. One-sentence overview
3. 2–4 themed sections with grouped insights and HN links
4. 1–2 sentence wrap-up

IMPORTANT: Only include topics that appear in the partial digests below. Do NOT add new information.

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
