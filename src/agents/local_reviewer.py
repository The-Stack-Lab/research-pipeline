"""
Stage 2 – Analysis: run enabled local Ollama models sequentially against
the combined raw research and save each review to research_reviews/.
"""
import logging
from pathlib import Path

import ollama

from src.utils import config, markdown

log = logging.getLogger(__name__)

REVIEW_PROMPT_TEMPLATE = """\
You are a critical research analyst. Below are independent research reports \
on the same topic, gathered from multiple web-search-enabled AI providers.

{combined_research}

---

Your task:
1. Identify areas of **consensus** — findings all or most sources agree on.
2. Identify **conflicts or contradictions** — where sources disagree.
3. Identify **gaps** — important angles or questions not covered by any source.
4. Flag any findings that appear **biased, unsupported, or low-confidence**.
5. Note which sources seem most reliable and why.

Structure your review with clear markdown headers for each section above.
Be thorough but concise. Do not repeat the raw research — analyse it.
"""


def _run_model(model: str, prompt: str) -> str:
    """Run a single Ollama model with keep_alive=0 to free RAM immediately after."""
    log.info(f"[{model}] Starting local inference...")
    response = ollama.chat(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        options={"num_ctx": 8192},
        keep_alive=0,  # unload model from RAM immediately after response
    )
    text = response["message"]["content"]
    log.info(f"[{model}] Done ({len(text)} chars)")
    return text


def run_analysis(raw_dir: Path, output_dir: Path) -> list[Path]:
    """
    Load all raw research, then run each enabled local model sequentially.
    Saves each review to output_dir/<model_safe_name>_review.md.
    Returns list of saved file paths.
    """
    combined = markdown.combine_mds(raw_dir, header="Combined Web Research")
    if not combined:
        raise RuntimeError(f"No markdown files found in {raw_dir}. Run discovery first.")

    prompt = REVIEW_PROMPT_TEMPLATE.format(combined_research=combined)
    saved: list[Path] = []

    for model in config.ENABLED_LOCAL_MODELS:
        try:
            review = _run_model(model, prompt)
        except Exception as e:
            log.error(f"[{model}] Failed: {e}. Skipping.")
            continue

        safe_name = model.replace(":", "_").replace("/", "_")
        path = markdown.write_md(output_dir, f"{safe_name}_review.md", review)
        log.info(f"[{model}] Saved → {path}")
        saved.append(path)

    if not saved:
        raise RuntimeError("Analysis stage produced no results. Check Ollama is running and models are pulled.")

    return saved
