# Architecture

## System Design

The pipeline has three stages: Discovery, Analysis, and Synthesis. Each stage has clear inputs, outputs, and responsibilities.

## Stage 1: Discovery (Parallel, External APIs)

**Purpose:** Gather independent web-search-enabled research from multiple providers.

**How it works:**
- The orchestrator receives a research prompt from the user.
- It fires the prompt to all configured web search providers simultaneously using async HTTP calls.
- Each provider returns a markdown document with its findings.
- All outputs are saved to `research_raw/` with provider-prefixed filenames (e.g., `perplexity_research.md`, `gemini_research.md`).

**Providers:**
- Perplexity API (web search native)
- Gemini Pro API (via Google Workspace, free)
- Claude API (web search enabled)
- ChatGPT API (web search enabled)
- Grok API (web search enabled)

**Prompt engineering:**
- The orchestrator wraps the user's prompt with instructions to return structured markdown.
- Each provider gets the same prompt to ensure independence.
- The prompt should instruct each model to cite sources, flag confidence levels, and structure findings with headers.

**Output:** 4-5 independent markdown files in `research_raw/`.

## Stage 2: Analysis (Sequential, Local Ollama Models)

**Purpose:** Run multiple local models against the raw research to identify consensus, conflicts, and gaps.

**How it works:**
- The orchestrator loads all raw markdown files from `research_raw/`.
- It feeds the combined research to each local model one at a time (sequential, not parallel, to stay within 16GB RAM).
- Each local model produces a review document analyzing: where providers agree, where they disagree, what's missing, what seems biased or unsupported.
- Reviews are saved to `research_reviews/`.

**Model sequence:**
1. DeepSeek R1 8B: First pass analysis. Identifies core consensus and major disagreements.
2. Qwen 2.5 7B: Second pass. Different analytical lens. Flags anything DeepSeek missed.
3. Phi-4 14B (optional): Deeper synthesis pass if the topic is complex. Skip for simpler research to save time.

**Model management:**
- Ollama loads one model at a time.
- After each model completes, it is unloaded before the next one loads.
- Use `ollama run <model>` or the Ollama Python library for inference.

**Output:** 2-3 review markdown files in `research_reviews/`.

## Stage 3: Synthesis (Local or API)

**Purpose:** Consolidate all reviews into a single, objective research synthesis document.

**How it works:**
- The orchestrator loads all review files from `research_reviews/`.
- A synthesis agent (either a local model or Claude API for higher quality) produces the final document.
- The final document is structured with: executive summary, key findings (consensus), areas of disagreement, gaps and limitations, source references.
- The final document is saved to `research_final/` and pushed to Notion.

**Synthesis agent options:**
- Local (DeepSeek or Qwen): Free, good enough for most topics.
- Claude API: Higher quality synthesis for complex or high-stakes research. Costs tokens but produces better output.
- Make this configurable so the user can choose per-run.

**Output:** Final synthesis markdown in `research_final/` and a Notion page.

## Data Flow Diagram

```
[User Prompt]
      │
      ▼
[Orchestrator]
      │
      ├──▶ [Perplexity API] ──▶ research_raw/perplexity.md
      ├──▶ [Gemini Pro API] ──▶ research_raw/gemini.md
      ├──▶ [Claude API]     ──▶ research_raw/claude.md
      ├──▶ [ChatGPT API]    ──▶ research_raw/chatgpt.md
      └──▶ [Grok API]       ──▶ research_raw/grok.md
                                        │
                                        ▼
                              [All raw MD files]
                                        │
                    ┌───────────────────┤ (sequential)
                    ▼                   ▼
          [DeepSeek R1 8B]     [Qwen 2.5 7B]
                    │                   │
                    ▼                   ▼
          research_reviews/    research_reviews/
          deepseek_review.md   qwen_review.md
                    │                   │
                    └─────────┬─────────┘
                              ▼
                    [Synthesis Agent]
                              │
                              ▼
                    research_final/synthesis.md
                              │
                              ▼
                      [Notion Writer]
                              │
                              ▼
                      [Notion Page]
```

## Error Handling

- If an external API fails or times out, log the failure and continue with available results. Do not block the entire pipeline for one provider.
- If a local model fails to load (RAM issue), skip it and note the gap in the synthesis.
- All errors should be logged to a `logs/` directory with timestamps.

## Configuration

- All provider endpoints, model names, and behavior should be configurable via a `config.yaml` or similar.
- The user should be able to enable/disable specific providers per run.
- The user should be able to choose which local models to run per run.
- The user should be able to choose local vs API for the synthesis step.
