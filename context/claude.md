# Research Pipeline Agent

## Project Overview

A consensus-based research pipeline that orchestrates multiple web-search-enabled LLMs in parallel, collects their independent findings, then uses local Ollama models to analyze, cross-reference, and synthesize a final objective research document. Output is written to Notion.

## Goals

- Fire off a single research prompt to multiple web-search-enabled models simultaneously (Perplexity, Gemini Pro, ChatGPT, Claude, Grok).
- Collect independent markdown outputs from each model.
- Run local Ollama models sequentially against the collected research to identify agreement, disagreement, gaps, and bias.
- Produce a final synthesis document that represents the objective consensus across all sources.
- Push the final output to a Notion workspace.

## Constraints

- Runs on a Mac Mini M4 with 16GB RAM and 256GB SSD.
- Local models run sequentially, not in parallel. Only one Ollama model loaded at a time.
- External API calls should be cost-conscious. Gemini Pro is free via Google Workspace. Perplexity API is cheap. Claude and ChatGPT tokens should be used intentionally.
- All API keys are stored in a local `.env` file.
- The system should be operable entirely via SSH/terminal (headless Mac Mini).

## Research Workflow (High Level)

1. User provides a research prompt.
2. Orchestrator sends the prompt to 4-5 web-search-enabled APIs in parallel.
3. Each API returns an independent markdown research output.
4. All outputs are saved to a `research_raw/` folder.
5. Local Ollama models (DeepSeek, Qwen, Phi) sequentially analyze the raw outputs, each producing their own review.
6. A synthesis agent consolidates all reviews into a final research document.
7. The final document is pushed to Notion.

## Tech Stack

- Python (CrewAI or LangChain for orchestration)
- Ollama (local model inference)
- LiteLLM (unified API interface for external providers)
- Notion API (final output delivery)
- dotenv (API key management)

## Local Models (Ollama)

- DeepSeek R1 8B: Primary local analysis/reasoning
- Qwen 2.5 7B: Secondary analysis, different analytical perspective
- Phi-4 14B: Final synthesis pass (heavier, use selectively)

## External APIs

- Perplexity API: Web search + research
- Gemini Pro API: Web search + research (free via Google Workspace)
- Claude API: Web search + research
- ChatGPT API: Web search + research
- Grok API: Web search + research

## Project Structure

```
research-agent/
├── claude.md
├── context/
│   ├── architecture.md
│   ├── implementation.md
│   └── dependencies.md
├── src/
│   ├── orchestrator.py        # Main pipeline controller
│   ├── agents/
│   │   ├── web_research.py    # Parallel web search agent
│   │   ├── local_reviewer.py  # Sequential local model reviewer
│   │   └── synthesizer.py     # Final synthesis agent
│   ├── outputs/
│   │   └── notion_writer.py   # Notion API integration
│   └── utils/
│       ├── config.py          # ENV loading, model config
│       └── markdown.py        # MD file read/write helpers
├── research_raw/              # Raw outputs from web search agents
├── research_reviews/          # Local model review outputs
├── research_final/            # Final synthesis documents
├── .env                       # API keys (not committed)
├── .env.example               # Template for required keys
└── requirements.txt
```
