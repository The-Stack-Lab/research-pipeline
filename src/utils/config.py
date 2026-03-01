"""
Config loader: reads .env and exposes typed settings for the pipeline.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from project root (two levels up from this file)
ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")


def _require(key: str) -> str:
    val = os.getenv(key)
    if not val:
        raise EnvironmentError(
            f"Missing required environment variable: {key}. "
            f"Copy .env.example to .env and fill in your keys."
        )
    return val


def _optional(key: str, default: str = "") -> str:
    return os.getenv(key, default)


# ── Paths ─────────────────────────────────────────────────────────────────────
RESEARCH_RAW_DIR = ROOT / "research_raw"
RESEARCH_REVIEWS_DIR = ROOT / "research_reviews"
RESEARCH_FINAL_DIR = ROOT / "research_final"
LOGS_DIR = ROOT / "logs"

for _d in (RESEARCH_RAW_DIR, RESEARCH_REVIEWS_DIR, RESEARCH_FINAL_DIR, LOGS_DIR):
    _d.mkdir(parents=True, exist_ok=True)


# ── Provider toggles (read from env, default all on) ──────────────────────────
ENABLED_PROVIDERS: list = [
    p.strip()
    for p in _optional("ENABLED_PROVIDERS", "perplexity,gemini,claude,grok").split(",")
    if p.strip()
]

ENABLED_LOCAL_MODELS: list = [
    m.strip()
    for m in _optional("ENABLED_LOCAL_MODELS", "deepseek-r1:8b,qwen2.5:7b").split(",")
    if m.strip()
]

SYNTHESIS_AGENT: str = _optional("SYNTHESIS_AGENT", "local")  # "local" or "claude"
SKIP_NOTION: bool = _optional("SKIP_NOTION", "false").lower() == "true"


# ── API keys (lazy — only accessed when the relevant provider is enabled) ─────
def perplexity_key():  return _require("PERPLEXITY_API_KEY")
def gemini_key():      return _require("GEMINI_API_KEY")
def anthropic_key():   return _require("ANTHROPIC_API_KEY")
def openai_key():      return _require("OPENAI_API_KEY")
def xai_key():         return _require("XAI_API_KEY")
def notion_token():    return _require("NOTION_API_TOKEN")
def notion_page_id():  return _require("NOTION_TARGET_PAGE_ID")


# ── LiteLLM model names ────────────────────────────────────────────────────────
PROVIDER_MODEL_MAP: dict = {
    "perplexity": "perplexity/sonar-pro",
    "gemini":     "gemini/gemini-2.5-flash",
    "claude":     "claude-sonnet-4-5",
    "chatgpt":    "gpt-4o",
    "grok":       "xai/grok-3",
}

# Local synthesis fallback model (first enabled local model)
def local_synthesis_model() -> str:
    return ENABLED_LOCAL_MODELS[0] if ENABLED_LOCAL_MODELS else "deepseek-r1:8b"
