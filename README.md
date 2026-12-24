# HN Digest

A LangGraph agent that fetches the top tech stories from [Hacker News](https://news.ycombinator.com/) each day, filters them for IT-sector relevance (AI, chips, cloud, security, open source, industry), summarises them with an LLM, and optionally delivers the digest via email and Telegram.

## How it works

```
fetch_stories → filter_ai_stories → format_stories → generate_digest → (email + telegram)
```

1. **fetch_stories** – queries the [Algolia HN Search API](https://hn.algolia.com/api) (`search_by_date`) with a server-side time filter (`created_at_i > now - HN_HOURS`). One paginated request returns full story data — no per-item fetches needed.
2. **filter_ai_stories** – keeps stories relevant to AI, chips, cloud, software, security, open source, and the wider IT industry, provided they meet `HN_MIN_SCORE`.
3. **format_stories** – renders the filtered stories into a compact text block for the LLM.
4. **generate_digest** – calls a Gemini LLM to produce a readable daily digest.
5. **deliver** – sends the digest as plain-text email and generates an MP3
   audio version for Telegram. Telegram receives audio only.

## Setup

### 1. Copy the env file

```bash
cp .env.example .env
```

Fill in at least `GOOGLE_API_KEY`.

### 2. Install dependencies

```bash
uv sync
```

### 3. Run

```bash
uv run python main.py
```

The optional `--feed` argument is retained for backward compatibility. The
Algolia time-window query is used for either value, and results are ranked by
HN score after filtering.

## Configuration

| Variable | Default | Description |
|---|---|---|
| `GOOGLE_API_KEY` | — | Gemini API key (**required**) |
| `LLM_MODEL` | `gemini-3.8-flash` | Gemini model name |
| `LLM_FALLBACK_MODELS` | `gemini-3.5-flash-lite,gemini-3.1-flash-lite` | Comma-separated Lite fallback models |
| `LLM_TEMPERATURE` | `0.7` | LLM temperature |
| `HN_HOURS` | `24` | Lookback window in hours |
| `HN_STORY_LIMIT` | `1000` | Stories fetched before filtering |
| `HN_AI_STORY_LIMIT` | `30` | Max tech stories included in digest |
| `HN_MIN_SCORE` | `10` | Minimum HN score threshold |
| `GMAIL_OAUTH_ENABLED` | `false` | Enable Gmail delivery |
| `SUMMARY_EMAIL_TO` | — | Recipient email address |
| `TELEGRAM_BOT_TOKEN` | — | Telegram bot token |
| `TELEGRAM_CHAT_ID` | — | Telegram chat/group ID |
| `EDGE_TTS_VOICE` | `en-US-AriaNeural` | Voice for the Telegram audio digest |
| `LOG_FILE` | — | Log file path (stdout if unset) |

## GitHub Actions schedule

[.github/workflows/daily-hn-digest.yml](.github/workflows/daily-hn-digest.yml)
runs every day at 13:00 UTC and can also be started manually. It uses the
`daily-agent` environment and expects the same Google, Telegram, and optional
Gmail secrets/variables used by the alpha digest workflow.

## Hacker News API

Stories are fetched from the public Algolia Hacker News Search API:

```text
https://hn.algolia.com/api/v1/search_by_date
```

The request applies `tags=story` and
`numericFilters=created_at_i>NOW-HN_HOURS`, then normalises Algolia's
`points`, `num_comments`, `author`, and `created_at_i` fields into the
agent's internal story model.
