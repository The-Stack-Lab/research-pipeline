# Implementation Guide

## Environment

- Machine: Mac Mini M4, 16GB RAM, 256GB SSD
- OS: macOS (headless, SSH access only)
- Python: 3.11+ (install via Homebrew if not present)
- Ollama: Already installed and running
- All work done via terminal/SSH

## Setup Steps

### 1. Create project directory

```bash
mkdir -p ~/projects/research-agent/src/{agents,outputs,utils}
mkdir -p ~/projects/research-agent/{research_raw,research_reviews,research_final,logs,context}
cd ~/projects/research-agent
```

### 2. Python environment

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Pull Ollama models

```bash
ollama pull deepseek-r1:8b
ollama pull qwen2.5:7b
ollama pull phi4:14b
```

Note: Phi-4 14B will use most of the 16GB RAM. Only pull if you plan to use it. DeepSeek and Qwen are the primary workhorses.

### 4. Configure environment variables

Copy `.env.example` to `.env` and fill in your API keys. See `dependencies.md` for the full list.

### 5. Configure Notion integration

- Create a Notion integration at https://www.notion.so/my-integrations
- Get the integration token
- Share the target Notion database/page with the integration
- Add the token and target page ID to `.env`

## Key Libraries

### requirements.txt

```
crewai>=0.28.0
litellm>=1.0.0
ollama>=0.1.0
python-dotenv>=1.0.0
notion-client>=2.0.0
aiohttp>=3.9.0
pyyaml>=6.0.0
```

### Why these libraries

- **CrewAI**: Agent orchestration framework. Defines agents, tasks, and workflows. Handles sequential and parallel execution.
- **LiteLLM**: Unified interface for all LLM providers. One function call works for Claude, Gemini, ChatGPT, Perplexity, and Ollama. Handles auth, retries, and response normalization.
- **ollama**: Python client for local Ollama inference.
- **python-dotenv**: Loads `.env` file into environment variables.
- **notion-client**: Official Notion API client for Python.
- **aiohttp**: Async HTTP for parallel API calls to web search providers.
- **pyyaml**: Config file parsing.

## CrewAI Agent Definitions

### Web Research Agent

- Role: Independent web researcher
- Goal: Search the web for comprehensive information on the given topic
- Backstory: You are a thorough researcher who cites sources and flags confidence levels
- LLM: Configured per-provider via LiteLLM (one instance per provider)
- Output: Structured markdown with headers, findings, sources

### Local Review Agent

- Role: Research analyst and critic
- Goal: Analyze multiple research outputs to identify consensus, conflicts, gaps, and bias
- Backstory: You are a skeptical analyst who cross-references multiple sources
- LLM: Ollama (DeepSeek, then Qwen, sequential)
- Input: All files from `research_raw/`
- Output: Review markdown in `research_reviews/`

### Synthesis Agent

- Role: Research synthesizer
- Goal: Produce a single objective synthesis from multiple independent reviews
- Backstory: You produce balanced, well-structured research summaries that clearly separate consensus from disagreement
- LLM: Configurable (local Ollama or Claude API)
- Input: All files from `research_reviews/`
- Output: Final markdown in `research_final/`

### Notion Writer

- Not an LLM agent. A utility function that takes the final markdown and creates/updates a Notion page.
- Uses the notion-client library.
- Formats markdown into Notion blocks.

## Running the Pipeline

```bash
cd ~/projects/research-agent
source .venv/bin/activate
python src/orchestrator.py --prompt "Your research question here"
```

### Optional flags (to implement)

```
--providers perplexity,gemini,claude    # Choose which web search providers
--local-models deepseek,qwen           # Choose which local reviewers
--synthesis local|claude                # Choose synthesis agent
--skip-notion                          # Don't push to Notion
--verbose                              # Detailed logging
```

## Prompt Template

The orchestrator wraps the user's prompt before sending to providers:

```
You are conducting independent research on the following topic.

TOPIC: {user_prompt}

Instructions:
- Search the web thoroughly for current, reliable information.
- Structure your findings in markdown with clear headers.
- Cite your sources with URLs where possible.
- Flag your confidence level (high/medium/low) for each major finding.
- Note any areas where information is limited or conflicting.
- Be comprehensive but concise. Aim for 1000-2000 words.
```

## Ollama Model Management

To avoid RAM issues, explicitly unload models between runs:

```python
import ollama

# Run inference
response = ollama.chat(model='deepseek-r1:8b', messages=[...])

# Unload model to free RAM
ollama.delete('deepseek-r1:8b')  # or use the /api/generate endpoint with keep_alive=0
```

Better approach using keep_alive:

```python
response = ollama.chat(
    model='deepseek-r1:8b',
    messages=[...],
    keep_alive=0  # Unload immediately after response
)
```
