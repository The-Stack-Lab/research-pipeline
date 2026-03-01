# Dependencies

Everything the project needs before it can be built and run. Walk through each section and provide what's needed.

## API Keys

Create a `.env` file in the project root with the following variables. A `.env.example` template should be generated during setup.

```
# Perplexity
PERPLEXITY_API_KEY=

# Google Gemini (via Google AI Studio or Workspace)
GEMINI_API_KEY=

# Anthropic (Claude)
ANTHROPIC_API_KEY=

# OpenAI (ChatGPT)
OPENAI_API_KEY=

# Grok (xAI)
XAI_API_KEY=

# Notion
NOTION_API_TOKEN=
NOTION_TARGET_PAGE_ID=
```

### Where to get each key

- **Perplexity**: https://docs.perplexity.ai/ (sign up, generate API key)
- **Gemini**: https://aistudio.google.com/apikey (or via Google Workspace admin if using Workspace tier)
- **Claude**: https://console.anthropic.com/ (API keys section)
- **ChatGPT**: https://platform.openai.com/api-keys
- **Grok**: https://console.x.ai/ (xAI API access)
- **Notion**: https://www.notion.so/my-integrations (create integration, copy token)

### Notion setup

1. Create an integration at the link above.
2. Copy the "Internal Integration Token" into `NOTION_API_TOKEN`.
3. In your Notion workspace, create a page or database where research outputs will go.
4. Share that page with your integration (click "..." menu on the page, then "Add connections", find your integration).
5. Copy the page ID from the URL (the 32-character string after the page name) into `NOTION_TARGET_PAGE_ID`.

## System Requirements (Mac Mini)

These should already be in place from initial setup:

- **Homebrew**: `/opt/homebrew/bin/brew`
- **Python 3.11+**: `brew install python@3.11` (if not present)
- **Ollama**: Should already be installed and running
- **Git**: Should already be available via Xcode CLI tools

Verify:

```bash
brew --version
python3 --version
ollama --version
git --version
```

## Ollama Models

Pull these before first run:

```bash
ollama pull deepseek-r1:8b
ollama pull qwen2.5:7b
```

Optional (uses most of 16GB RAM):

```bash
ollama pull phi4:14b
```

## Python Packages

All listed in `requirements.txt`. Installed via:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Packages needed:
- crewai
- litellm
- ollama
- python-dotenv
- notion-client
- aiohttp
- pyyaml

## Folder Structure

The orchestrator should create these on first run if they don't exist:

```
research_raw/        # Raw outputs from web search agents
research_reviews/    # Local model review outputs
research_final/      # Final synthesis documents
logs/                # Error and run logs
```

## Cost Estimates

- **Gemini Pro**: Free via Google Workspace
- **Perplexity API**: ~$5 per 1,000 requests (sonar model)
- **Claude API**: ~$15/M input tokens, ~$75/M output tokens (Opus). Use Sonnet ($3/$15) for review tasks to save cost.
- **ChatGPT API**: ~$2.50/M input, ~$10/M output (GPT-4o)
- **Grok API**: Check current pricing at https://console.x.ai/
- **Ollama (local)**: Free

A typical research run hitting all 5 providers and running 2 local reviews would cost roughly $0.05-0.30 depending on output length. Gemini and local models are free. The bulk of cost comes from Claude if used for synthesis.

## Pre-flight Checklist

Before first run, confirm:

- [ ] `.env` file exists with all required keys filled in
- [ ] Ollama is running (`ollama list` returns models)
- [ ] DeepSeek and Qwen models are pulled
- [ ] Python venv is created and packages installed
- [ ] Notion integration is created and page is shared with it
- [ ] `research_raw/`, `research_reviews/`, `research_final/`, `logs/` directories exist
