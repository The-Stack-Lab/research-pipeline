# research-pi

A web research agent built with [pi](https://shittycodingagent.ai). The agent can search the web, read pages, and save structured markdown notes — all from a natural language prompt.

## Quick Start

```bash
cd ~/projects/research-pi
pi
```

Then just ask:
> "Research the current state of quantum computing"

The agent will search, read sources, synthesize findings, and save a structured note to `notes/`.

## Setup

### Optional: Better Search Results

Set the Brave Search API key for richer, more relevant results:

```bash
export BRAVE_API_KEY=your-key-here
```

Get a free key (2,000 queries/month) at: https://brave.com/search/api/

Without it, the agent falls back to DuckDuckGo Instant Answers.

## What's Included

```
research-pi/
├── .pi/
│   ├── extensions/
│   │   └── research-tools.ts   # web_search, fetch_page, save_note tools
│   └── skills/
│       └── research/
│           └── SKILL.md        # Research workflow guidance for the agent
├── notes/                      # Research notes saved here
├── AGENTS.md                   # Project context loaded at startup
└── README.md
```

### Custom Tools (`research-tools.ts`)

| Tool | What it does |
|------|-------------|
| `web_search` | Search the web. Brave API (if key set) or DuckDuckGo fallback. |
| `fetch_page` | Fetch any URL and extract readable text (strips scripts/nav/ads). |
| `save_note` | Save a markdown note to `notes/`. Supports write or append mode. |

### Research Skill (`research/SKILL.md`)

Guides the agent through a structured research workflow:
1. Clarify the goal
2. Run multiple searches with varied queries
3. Read the most relevant pages
4. Synthesize findings across sources
5. Save a well-structured markdown report

## Example Prompts

```
Research the current state of fusion energy
```
```
Look up TypeScript 5.x features and save a summary note
```
```
Research climate change policy in Europe — focus on recent legislation
```
```
Find and compare the top vector databases for AI applications
```

## Notes Format

Notes are saved to `notes/` as markdown files with:
- A summary
- Key findings with citations
- Detailed sections
- Open questions
- Source list

## Tips

- Be specific in your research requests for better results
- Ask follow-up questions to dig deeper into a topic
- Use `/skill:research` to explicitly load the research workflow
- Notes accumulate in `notes/` — you can ask the agent to compare or synthesize across them
