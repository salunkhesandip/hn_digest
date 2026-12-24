"""Configuration and constants for the HN Digest agent."""

import logging
import os
from datetime import datetime

# ── Logging ──────────────────────────────────────────────────────────────
_log_format = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
_handlers: list[logging.Handler] = [logging.StreamHandler()]

_log_file = os.getenv("LOG_FILE")
if _log_file:
    _ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    _base, _ext = os.path.splitext(_log_file)
    _log_file = f"{_base}_{_ts}{_ext or '.log'}"
    if os.path.dirname(_log_file):
        os.makedirs(os.path.dirname(_log_file), exist_ok=True)
    _handlers.append(logging.FileHandler(_log_file, mode="a", encoding="utf-8"))

logging.basicConfig(
    level=logging.INFO,
    format=_log_format,
    handlers=_handlers,
)
logger = logging.getLogger("hn_digest")

# Suppress noisy AFC info/warning messages from google_genai SDK
logging.getLogger("google_genai.models").setLevel(logging.ERROR)

# ── LLM ──────────────────────────────────────────────────────────────────
DEFAULT_LLM_MODEL = "gemini-3.8-flash"
LLM_FALLBACK_MODELS = (
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
)
DEFAULT_TEMPERATURE = 0.7
LLM_TIMEOUT = 120

# ── Hacker News ───────────────────────────────────────────────────────────
# Algolia HN Search API — supports server-side time filtering, returns full
# story data in a single paginated request (no per-item fetches needed).
HN_ALGOLIA_URL = "https://hn.algolia.com/api/v1/search_by_date"

DEFAULT_STORY_LIMIT = 500    # Stories to fetch before keyword/score filtering
DEFAULT_AI_STORY_LIMIT = 20  # Max stories to include in digest
DEFAULT_MIN_SCORE = 10        # Minimum HN score — keep low; fresh 24h stories haven't accumulated many votes
DEFAULT_HN_HOURS = 24         # Lookback window in hours
HN_TIMEOUT = 30               # HTTP timeout in seconds

# ── Tech/AI keyword filter ────────────────────────────────────────────────
# Matches stories relevant to the IT sector: AI, chips, software, cloud, etc.
AI_KEYWORDS: frozenset[str] = frozenset({
    # AI & ML
    "ai", "artificial intelligence", "machine learning", "ml",
    "llm", "large language model", "gpt", "chatgpt", "openai",
    "anthropic", "claude", "gemini", "mistral", "llama",
    "deep learning", "neural network", "neural net",
    "transformer", "diffusion model", "stable diffusion",
    "midjourney", "dall-e", "dall·e",
    "reinforcement learning", "rlhf",
    "natural language processing", "nlp",
    "computer vision", "image generation",
    "autonomous", "robotics", "agents", "multimodal",
    "hugging face", "pytorch", "tensorflow",
    "generative ai", "genai", "foundation model",
    "reasoning model", "copilot", "agentic",
    # Chips & hardware
    "chip", "chips", "semiconductor", "semiconductors",
    "gpu", "tpu", "npu", "asic", "fpga",
    "nvidia", "amd", "intel", "qualcomm", "arm",
    "tsmc", "samsung foundry", "broadcom",
    "cpu", "processor", "wafer", "fab", "foundry",
    "memory", "hbm", "dram", "nand", "ssd",
    # Cloud & infrastructure
    "cloud", "aws", "azure", "google cloud", "gcp",
    "data center", "datacenter", "hyperscaler",
    "kubernetes", "docker", "serverless", "edge computing",
    "infrastructure", "devops", "platform engineering",
    # Software & development
    "open source", "github", "developer", "api",
    "programming", "compiler", "runtime", "framework",
    "rust", "python", "typescript", "webassembly", "wasm",
    "linux", "kernel", "operating system",
    # Cybersecurity
    "security", "vulnerability", "exploit", "breach",
    "ransomware", "malware", "zero-day", "cve",
    "encryption", "privacy", "surveillance",
    # Industry & policy
    "startup", "ipo", "acquisition", "merger",
    "regulation", "antitrust", "patent",
    "big tech", "apple", "google", "meta", "microsoft", "amazon",
    "quantum computing", "quantum",
})

# ── Chunking ──────────────────────────────────────────────────────────────
CHUNK_SIZE = 50  # stories per LLM call before chunk-and-merge

# ── Retry ─────────────────────────────────────────────────────────────────
MAX_RETRIES = 2
RETRY_BACKOFF_BASE = 2

# ── Error messages ────────────────────────────────────────────────────────
MISSING_GOOGLE_KEY_ERROR = (
    "Missing Google API key. Please set GOOGLE_API_KEY environment variable."
)
