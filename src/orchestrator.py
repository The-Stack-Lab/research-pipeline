"""
Main pipeline orchestrator.

Usage:
    python src/orchestrator.py --prompt "Your research question here"

Optional flags:
    --providers perplexity,gemini,claude    Override enabled providers
    --local-models deepseek-r1:8b,qwen2.5:7b  Override local reviewer models
    --synthesis local|claude               Override synthesis agent
    --skip-notion                          Skip Notion upload
    --verbose                              Debug logging
"""
import argparse
import asyncio
import datetime
import logging
import sys
from pathlib import Path

# Make sure src/ is importable regardless of where the script is run from
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.agents.web_research import run_discovery
from src.agents.local_reviewer import run_analysis
from src.agents.synthesizer import run_synthesis
from src.outputs.notion_writer import push_to_notion
from src.utils import config


def setup_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    fmt = "%(asctime)s  %(levelname)-8s  %(message)s"
    logging.basicConfig(
        level=level,
        format=fmt,
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(config.LOGS_DIR / f"run_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.log"),
        ],
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Consensus Research Pipeline")
    parser.add_argument("--prompt", required=True, help="Research question or topic")
    parser.add_argument("--providers", help="Comma-separated list of providers to use")
    parser.add_argument("--local-models", help="Comma-separated list of local Ollama models")
    parser.add_argument("--synthesis", choices=["local", "claude"], help="Synthesis agent to use")
    parser.add_argument("--skip-notion", action="store_true", help="Skip Notion upload")
    parser.add_argument("--verbose", action="store_true", help="Enable debug logging")
    return parser.parse_args()


def apply_overrides(args: argparse.Namespace) -> None:
    """Override config values with CLI flags if provided."""
    if args.providers:
        config.ENABLED_PROVIDERS[:] = [p.strip() for p in args.providers.split(",") if p.strip()]
    if args.local_models:
        config.ENABLED_LOCAL_MODELS[:] = [m.strip() for m in args.local_models.split(",") if m.strip()]
    if args.synthesis:
        config.SYNTHESIS_AGENT = args.synthesis
    if args.skip_notion:
        config.SKIP_NOTION = True


async def run_pipeline(prompt: str) -> None:
    log = logging.getLogger(__name__)
    run_ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

    # Use timestamped subdirs so parallel or sequential runs don't overwrite each other
    raw_dir = config.RESEARCH_RAW_DIR / run_ts
    reviews_dir = config.RESEARCH_REVIEWS_DIR / run_ts
    final_dir = config.RESEARCH_FINAL_DIR / run_ts
    for d in (raw_dir, reviews_dir, final_dir):
        d.mkdir(parents=True, exist_ok=True)

    # ── Stage 1: Discovery ────────────────────────────────────────────────────
    log.info("=" * 60)
    log.info("STAGE 1 — DISCOVERY")
    log.info(f"Providers: {config.ENABLED_PROVIDERS}")
    log.info("=" * 60)

    raw_files = await run_discovery(prompt, raw_dir)
    log.info(f"Discovery complete. {len(raw_files)} provider(s) returned results.")

    # ── Stage 2: Analysis ─────────────────────────────────────────────────────
    log.info("=" * 60)
    log.info("STAGE 2 — ANALYSIS")
    log.info(f"Local models: {config.ENABLED_LOCAL_MODELS}")
    log.info("=" * 60)

    review_files = run_analysis(raw_dir, reviews_dir)
    log.info(f"Analysis complete. {len(review_files)} review(s) produced.")

    # ── Stage 3: Synthesis ────────────────────────────────────────────────────
    log.info("=" * 60)
    log.info("STAGE 3 — SYNTHESIS")
    log.info(f"Synthesis agent: {config.SYNTHESIS_AGENT}")
    log.info("=" * 60)

    synthesis_path = run_synthesis(reviews_dir, final_dir)
    log.info(f"Synthesis complete → {synthesis_path}")

    # ── Output: Notion ────────────────────────────────────────────────────────
    if not config.SKIP_NOTION:
        log.info("=" * 60)
        log.info("OUTPUT — NOTION")
        log.info("=" * 60)
        title = f"Research: {prompt[:80]}"
        url = push_to_notion(synthesis_path, title=title)
        log.info(f"Notion page created: {url}")
    else:
        log.info("Notion upload skipped (--skip-notion).")

    log.info("=" * 60)
    log.info("PIPELINE COMPLETE")
    log.info(f"Raw research:  {raw_dir}")
    log.info(f"Reviews:       {reviews_dir}")
    log.info(f"Final output:  {synthesis_path}")
    log.info("=" * 60)


def main() -> None:
    args = parse_args()
    setup_logging(args.verbose)
    apply_overrides(args)
    asyncio.run(run_pipeline(args.prompt))


if __name__ == "__main__":
    main()
