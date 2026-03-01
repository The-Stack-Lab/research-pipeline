"""
Stage 1 – Discovery: fire the research prompt to all enabled web-search
providers in parallel and save each response to research_raw/.
"""
import asyncio
import logging
import os
from pathlib import Path

import litellm

from src.utils import config, markdown

log = logging.getLogger(__name__)

RESEARCH_PROMPT_TEMPLATE = """\
You are conducting independent research on the following topic.

TOPIC: {prompt}

Instructions:
- Search the web thoroughly for current, reliable information.
- Structure your findings in markdown with clear headers.
- Cite your sources with URLs where possible.
- Flag your confidence level (high/medium/low) for each major finding.
- Note any areas where information is limited or conflicting.
- Be comprehensive but concise. Aim for 1000-2000 words.
"""


def _set_api_keys() -> None:
    """Push API keys into the environment so LiteLLM can pick them up."""
    key_map = {
        "perplexity": ("PERPLEXITY_API_KEY", config.perplexity_key),
        "gemini":     ("GEMINI_API_KEY",     config.gemini_key),
        "claude":     ("ANTHROPIC_API_KEY",  config.anthropic_key),
        "chatgpt":    ("OPENAI_API_KEY",     config.openai_key),
        "grok":       ("XAI_API_KEY",        config.xai_key),
    }
    # LiteLLM needs GOOGLE_API_KEY set for the gemini/ prefix to route to
    # Google AI Studio (not VertexAI)
    gemini_val = os.environ.get("GEMINI_API_KEY", "")
    if gemini_val:
        os.environ["GOOGLE_API_KEY"] = gemini_val
    for provider in config.ENABLED_PROVIDERS:
        env_var, getter = key_map[provider]
        if not os.environ.get(env_var):
            try:
                os.environ[env_var] = getter()
            except EnvironmentError as e:
                log.warning(str(e))


async def _query_provider(provider: str, prompt: str) -> tuple:
    """
    Call a single provider via LiteLLM and return (provider, markdown_text).
    Returns (provider, None) on failure.
    """
    model = config.PROVIDER_MODEL_MAP[provider]
    messages = [{"role": "user", "content": RESEARCH_PROMPT_TEMPLATE.format(prompt=prompt)}]

    try:
        log.info(f"[{provider}] Starting request...")
        response = await litellm.acompletion(model=model, messages=messages, timeout=120)
        text = response.choices[0].message.content
        log.info(f"[{provider}] Done ({len(text)} chars)")
        return provider, text
    except Exception as e:
        log.error(f"[{provider}] Failed: {e}")
        return provider, None


async def run_discovery(prompt: str, output_dir: Path) -> list[Path]:
    """
    Fire all enabled providers in parallel.
    Saves each successful result to output_dir/<provider>.md.
    Returns list of saved file paths.
    """
    _set_api_keys()

    tasks = [_query_provider(p, prompt) for p in config.ENABLED_PROVIDERS]
    results = await asyncio.gather(*tasks)

    saved: list[Path] = []
    for provider, text in results:
        if text is None:
            log.warning(f"[{provider}] Skipping — no output.")
            continue
        path = markdown.write_md(output_dir, f"{provider}.md", text)
        log.info(f"[{provider}] Saved → {path}")
        saved.append(path)

    if not saved:
        raise RuntimeError("Discovery stage produced no results. Check API keys and provider config.")

    return saved
