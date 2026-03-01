"""
Stage 3 – Synthesis: consolidate all local reviews into one final
research document. Can use a local Ollama model or Claude API.
"""
import logging
import os
from pathlib import Path

import ollama
import litellm

from src.utils import config, markdown

log = logging.getLogger(__name__)

SYNTHESIS_PROMPT_TEMPLATE = """\
You are a senior research synthesizer. Below are independent analytical \
reviews of web research reports on the same topic.

{combined_reviews}

---

Produce a single, well-structured final research document with these sections:

## Executive Summary
A concise 2-3 paragraph overview of the most important findings.

## Key Findings (Consensus)
Bullet-point findings that all or most sources agree on. Include confidence levels.

## Areas of Disagreement
Where sources conflict. Present both sides fairly.

## Gaps and Open Questions
What is not yet known or not covered by the available research.

## Source Reliability Notes
Brief commentary on which sources/providers seemed most reliable and why.

## References
A consolidated list of URLs and sources cited across all research.

---

Write for a knowledgeable audience. Be objective, precise, and well-cited.
"""


def _synthesize_local(prompt: str) -> str:
    model = config.local_synthesis_model()
    log.info(f"[synthesizer] Using local model: {model}")
    response = ollama.chat(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        options={"num_ctx": 8192},
        keep_alive=0,
    )
    return response["message"]["content"]


def _synthesize_claude(prompt: str) -> str:
    log.info("[synthesizer] Using Claude API")
    if not os.environ.get("ANTHROPIC_API_KEY"):
        os.environ["ANTHROPIC_API_KEY"] = config.anthropic_key()
    response = litellm.completion(
        model="claude-sonnet-4-5",
        messages=[{"role": "user", "content": prompt}],
        timeout=120,
    )
    return response.choices[0].message.content


def run_synthesis(reviews_dir: Path, output_dir: Path) -> Path:
    """
    Combine all review files and produce the final synthesis document.
    Saves to output_dir/synthesis.md. Returns the path.
    """
    combined = markdown.combine_mds(reviews_dir, header="Combined Analytical Reviews")
    if not combined:
        raise RuntimeError(f"No review files found in {reviews_dir}. Run analysis first.")

    prompt = SYNTHESIS_PROMPT_TEMPLATE.format(combined_reviews=combined)

    agent = config.SYNTHESIS_AGENT.lower()
    if agent == "claude":
        text = _synthesize_claude(prompt)
    else:
        text = _synthesize_local(prompt)

    path = markdown.write_md(output_dir, "synthesis.md", text)
    log.info(f"[synthesizer] Saved → {path}")
    return path
