# HN Digest

A LangGraph agent that fetches the top tech stories from [Hacker News](https://news.ycombinator.com/) each day, filters them for IT-sector relevance (AI, chips, cloud, security, open source, industry), summarises them with an LLM, and optionally delivers the digest via email and Telegram.

## How it works

```
fetch_stories → filter_ai_stories → format_stories → generate_digest → (email + telegram)
```

1. **fetch_stories** – queries the [Algolia HN Search API](https://hn.algolia.com/api) (`search_by_date`) with a server-side time filter (`created_at_i > now - HN_HOURS`). One paginated request returns full story data — no per-item fetches needed.
2. **filter_ai_stories** – keeps stories whose title or URL matches AI/ML keywords and whose score meets `HN_MIN_SCORE`.
3. **format_stories** – renders the filtered stories into a compact text block for the LLM.
4. **generate_digest** – calls a Gemini LLM to produce a readable daily digest.
5. **deliver** – sends the digest as a plain-text email and/or a Telegram message.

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

Pass `--feed best` to use the HN *best* stories list instead of *top*:

```bash
uv run python main.py --feed best
```

## Configuration

| Variable | Default | Description |
|---|---|---|
| `GOOGLE_API_KEY` | — | Gemini API key (**required**) |
| `LLM_MODEL` | `gemini-3.8-flash` | Gemini model name |
| `LLM_FALLBACK_MODELS` | `gemini-3.5-flash-lite,gemini-3.1-flash-lite` | Comma-separated Lite fallback models |
| `LLM_TEMPERATURE` | `0.7` | LLM temperature |
| `HN_HOURS` | `24` | Lookback window in hours |
| `HN_STORY_LIMIT` | `200` | Stories fetched before filtering |
| `HN_AI_STORY_LIMIT` | `20` | Max AI stories included in digest |
| `HN_MIN_SCORE` | `50` | Minimum HN score threshold |
| `GMAIL_OAUTH_ENABLED` | `false` | Enable Gmail delivery |
| `SUMMARY_EMAIL_TO` | — | Recipient email address |
| `TELEGRAM_BOT_TOKEN` | — | Telegram bot token |
| `TELEGRAM_CHAT_ID` | — | Telegram chat/group ID |
| `LOG_FILE` | — | Log file path (stdout if unset) |

## Hacker News API

Stories are fetched from the public, unauthenticated HN Firebase API:

- Top stories: `https://hacker-news.firebaseio.com/v0/topstories.json`
- Best stories: `https://hacker-news.firebaseio.com/v0/beststories.json`
- Item detail: `https://hacker-news.firebaseio.com/v0/item/{id}.json`
