# Research Agent

This is a web research assistant project powered by pi. The agent can search the web, read pages, and save structured notes.

## Custom Tools

| Tool | Description |
|------|-------------|
| `web_search` | Search the web. Uses Brave Search API if `BRAVE_API_KEY` is set, falls back to DuckDuckGo. |
| `fetch_page` | Fetch and extract readable text from any URL. |
| `save_note` | Save a markdown research note to `notes/`. |

## Research Skill

The `research` skill guides structured research: search → read → synthesize → save.
Invoke it explicitly with `/skill:research` or just describe what you want to research — the agent will load it automatically.

## Notes Directory

Research notes are saved to `notes/` in this project directory. Feel free to read, edit, or share them.

## Setup

For best search results, set the Brave Search API key (free tier: 2,000 queries/month):

```bash
export BRAVE_API_KEY=your-key-here
```

Get a free key at: https://brave.com/search/api/

Without the key, the agent falls back to DuckDuckGo Instant Answers, which works for many topics but returns fewer results.

## Example Prompts

- "Research the current state of fusion energy"
- "Find information about TypeScript 5.x new features and save a note"
- "Research the pros and cons of different database indexing strategies"
- "Look up recent AI safety research papers and summarize the key findings"
