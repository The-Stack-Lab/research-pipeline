/**
 * Research Agent Tools Extension
 *
 * Provides three custom tools for web research:
 *   - web_search: Search the web via Brave Search API (or DuckDuckGo fallback)
 *   - fetch_page: Fetch and extract readable text from any URL
 *   - save_note: Save structured research notes to the notes/ directory
 *
 * Setup (optional, for better search results):
 *   export BRAVE_API_KEY=your-key-here
 *   Get a free key at https://brave.com/search/api/
 */

import type { ExtensionAPI } from "@mariozechner/pi-coding-agent";
import {
	DEFAULT_MAX_BYTES,
	DEFAULT_MAX_LINES,
	formatSize,
	truncateHead,
} from "@mariozechner/pi-coding-agent";
import { Text } from "@mariozechner/pi-tui";
import { Type } from "@sinclair/typebox";
import * as fs from "node:fs";
import * as path from "node:path";

// ─── Types ───────────────────────────────────────────────────────────────────

interface SearchResult {
	title: string;
	url: string;
	description: string;
}

interface WebSearchDetails {
	query: string;
	resultCount: number;
	source: "brave" | "duckduckgo";
}

interface FetchPageDetails {
	url: string;
	status: number;
	truncated: boolean;
	error?: boolean;
}

interface SaveNoteDetails {
	filename: string;
	mode: string;
	filePath: string;
	bytesWritten: number;
}

// ─── HTML → Text helper ───────────────────────────────────────────────────────

function htmlToText(html: string): string {
	return html
		// Remove script and style blocks entirely
		.replace(/<script[\s\S]*?<\/script>/gi, "")
		.replace(/<style[\s\S]*?<\/style>/gi, "")
		// Remove common non-content elements
		.replace(/<nav[\s\S]*?<\/nav>/gi, "")
		.replace(/<header[\s\S]*?<\/header>/gi, "")
		.replace(/<footer[\s\S]*?<\/footer>/gi, "")
		.replace(/<aside[\s\S]*?<\/aside>/gi, "")
		// Turn block elements into newlines
		.replace(/<\/?(?:h[1-6]|p|div|li|ul|ol|blockquote|pre|article|section|br|tr|td|th)[^>]*>/gi, "\n")
		// Strip all remaining tags
		.replace(/<[^>]+>/g, "")
		// Decode common HTML entities
		.replace(/&nbsp;/g, " ")
		.replace(/&amp;/g, "&")
		.replace(/&lt;/g, "<")
		.replace(/&gt;/g, ">")
		.replace(/&quot;/g, '"')
		.replace(/&#39;/g, "'")
		.replace(/&apos;/g, "'")
		.replace(/&#(\d+);/g, (_, code) => String.fromCharCode(Number(code)))
		// Normalize whitespace
		.replace(/[ \t]+/g, " ")
		.replace(/\n[ \t]+/g, "\n")
		.replace(/[ \t]+\n/g, "\n")
		.replace(/\n{3,}/g, "\n\n")
		.trim();
}

// ─── Extension ───────────────────────────────────────────────────────────────

export default function (pi: ExtensionAPI) {

	// ── web_search ────────────────────────────────────────────────────────────

	pi.registerTool({
		name: "web_search",
		label: "Web Search",
		description: [
			"Search the web for information on any topic.",
			"Returns a list of results with titles, URLs, and descriptions.",
			"Uses the Brave Search API when BRAVE_API_KEY is set (recommended).",
			"Falls back to DuckDuckGo Instant Answers when no API key is configured.",
			"Run multiple searches with different queries for thorough research.",
		].join(" "),
		parameters: Type.Object({
			query: Type.String({ description: "The search query" }),
			count: Type.Optional(
				Type.Number({
					description: "Number of results to return (default: 10, max: 20)",
					minimum: 1,
					maximum: 20,
				}),
			),
		}),

		async execute(_toolCallId, params, signal, onUpdate, _ctx) {
			const query = params.query as string;
			const count = Math.min((params.count as number | undefined) ?? 10, 20);

			onUpdate?.({ content: [{ type: "text", text: `Searching: "${query}"...` }] });

			// ── Brave Search API ────────────────────────────────────────────────
			const braveKey = process.env.BRAVE_API_KEY;
			if (braveKey) {
				try {
					const url =
						`https://api.search.brave.com/res/v1/web/search` +
						`?q=${encodeURIComponent(query)}&count=${count}`;

					const response = await fetch(url, {
						signal,
						headers: {
							Accept: "application/json",
							"Accept-Encoding": "gzip",
							"X-Subscription-Token": braveKey,
						},
					});

					if (response.ok) {
						const data = (await response.json()) as any;
						const results: SearchResult[] = (data.web?.results ?? []).map((r: any) => ({
							title: r.title ?? "",
							url: r.url ?? "",
							description: r.description ?? "",
						}));

						const formatted = results
							.map((r, i) => `${i + 1}. **${r.title}**\n   URL: ${r.url}\n   ${r.description}`)
							.join("\n\n");

						return {
							content: [{ type: "text", text: formatted || "No results found." }],
							details: { query, resultCount: results.length, source: "brave" } as WebSearchDetails,
						};
					}
				} catch (_e) {
					// Fall through to DuckDuckGo
				}
			}

			// ── DuckDuckGo Instant Answer API (fallback) ───────────────────────
			const ddgUrl =
				`https://api.duckduckgo.com/?q=${encodeURIComponent(query)}` +
				`&format=json&no_html=1&skip_disambig=1`;

			const response = await fetch(ddgUrl, { signal });
			const data = (await response.json()) as any;

			const results: string[] = [];

			if (data.AbstractText) {
				results.push(`**${data.AbstractSource || "Summary"}**: ${data.AbstractText}\nURL: ${data.AbstractURL}`);
			}

			const flattenTopics = (topics: any[]) => {
				for (const topic of topics) {
					if (topic.Text && topic.FirstURL) {
						results.push(`- ${topic.Text}\n  URL: ${topic.FirstURL}`);
					} else if (Array.isArray(topic.Topics)) {
						flattenTopics(topic.Topics);
					}
					if (results.length >= count) break;
				}
			};
			if (Array.isArray(data.RelatedTopics)) {
				flattenTopics(data.RelatedTopics);
			}

			const hasBraveKey = !!braveKey;
			const tip = !hasBraveKey
				? "\n\n💡 Set BRAVE_API_KEY for richer search results (free tier available at https://brave.com/search/api/)"
				: "";

			return {
				content: [
					{
						type: "text",
						text: (results.join("\n\n") || "No results found.") + tip,
					},
				],
				details: { query, resultCount: results.length, source: "duckduckgo" } as WebSearchDetails,
			};
		},

		renderCall(args, theme) {
			let text = theme.fg("toolTitle", theme.bold("web_search "));
			text += theme.fg("accent", `"${args.query}"`);
			if (args.count) text += theme.fg("muted", ` (${args.count} results)`);
			return new Text(text, 0, 0);
		},

		renderResult(result, { expanded, isPartial }, theme) {
			const details = result.details as WebSearchDetails | undefined;
			if (isPartial) return new Text(theme.fg("warning", "Searching..."), 0, 0);
			if (!details || details.resultCount === 0) {
				return new Text(theme.fg("dim", "No results found"), 0, 0);
			}

			const sourceLabel = details.source === "brave" ? "Brave" : "DuckDuckGo";
			let text =
				theme.fg("success", `${details.resultCount} results`) +
				theme.fg("muted", ` via ${sourceLabel}`);

			if (expanded) {
				const content = result.content[0];
				if (content?.type === "text") {
					const lines = content.text.split("\n").slice(0, 30);
					text += "\n" + lines.map((l) => theme.fg("dim", l)).join("\n");
				}
			}
			return new Text(text, 0, 0);
		},
	});

	// ── fetch_page ────────────────────────────────────────────────────────────

	pi.registerTool({
		name: "fetch_page",
		label: "Fetch Page",
		description: [
			"Fetch and extract readable text content from a URL.",
			"Strips HTML tags, scripts, and navigation to return the main content.",
			`Output is truncated to ${DEFAULT_MAX_LINES} lines or ${formatSize(DEFAULT_MAX_BYTES)}, whichever comes first.`,
			"Use this after web_search to read the full content of promising pages.",
		].join(" "),
		parameters: Type.Object({
			url: Type.String({ description: "The URL to fetch" }),
		}),

		async execute(_toolCallId, params, signal, onUpdate, _ctx) {
			const { url } = params as { url: string };

			onUpdate?.({ content: [{ type: "text", text: `Fetching: ${url}` }] });

			let response: Response;
			try {
				response = await fetch(url, {
					signal,
					headers: {
						"User-Agent":
							"Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) " +
							"AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
						Accept: "text/html,application/xhtml+xml,text/plain,*/*",
						"Accept-Language": "en-US,en;q=0.9",
					},
					redirect: "follow",
				});
			} catch (err: any) {
				return {
					content: [{ type: "text", text: `Network error fetching ${url}: ${err.message}` }],
					details: { url, status: 0, truncated: false, error: true } as FetchPageDetails,
				};
			}

			if (!response.ok) {
				return {
					content: [
						{
							type: "text",
							text: `Failed to fetch ${url}: HTTP ${response.status} ${response.statusText}`,
						},
					],
					details: { url, status: response.status, truncated: false, error: true } as FetchPageDetails,
				};
			}

			const contentType = response.headers.get("content-type") ?? "";
			const raw = await response.text();

			const text = contentType.includes("html") ? htmlToText(raw) : raw.trim();

			const truncation = truncateHead(text, {
				maxLines: DEFAULT_MAX_LINES,
				maxBytes: DEFAULT_MAX_BYTES,
			});

			let resultText = truncation.content;
			if (truncation.truncated) {
				resultText +=
					`\n\n[Content truncated: showing ${truncation.outputLines} of ${truncation.totalLines} lines` +
					` (${formatSize(truncation.outputBytes)} of ${formatSize(truncation.totalBytes)})]`;
			}

			return {
				content: [{ type: "text", text: resultText }],
				details: {
					url,
					status: response.status,
					truncated: truncation.truncated,
				} as FetchPageDetails,
			};
		},

		renderCall(args, theme) {
			let text = theme.fg("toolTitle", theme.bold("fetch_page "));
			text += theme.fg("accent", args.url);
			return new Text(text, 0, 0);
		},

		renderResult(result, { expanded, isPartial }, theme) {
			const details = result.details as FetchPageDetails | undefined;
			if (isPartial) return new Text(theme.fg("warning", "Fetching..."), 0, 0);

			if (details?.error) {
				return new Text(theme.fg("error", `Failed: HTTP ${details.status}`), 0, 0);
			}

			let text = theme.fg("success", `HTTP ${details?.status ?? "?"}`);
			if (details?.truncated) text += theme.fg("warning", " (truncated)");

			if (expanded) {
				const content = result.content[0];
				if (content?.type === "text") {
					const lines = content.text.split("\n").slice(0, 20);
					text += "\n" + lines.map((l) => theme.fg("dim", l)).join("\n");
					if (content.text.split("\n").length > 20) {
						text += "\n" + theme.fg("muted", "...");
					}
				}
			}
			return new Text(text, 0, 0);
		},
	});

	// ── save_note ─────────────────────────────────────────────────────────────

	pi.registerTool({
		name: "save_note",
		label: "Save Note",
		description: [
			"Save research notes to the notes/ directory.",
			'Use mode "write" (default) to create or overwrite a file.',
			'Use mode "append" to add content to an existing file.',
			"Filenames should be descriptive kebab-case markdown files, e.g. 'quantum-computing.md'.",
		].join(" "),
		parameters: Type.Object({
			filename: Type.String({
				description: "Filename for the note (e.g. 'topic-name.md'). Will be saved in notes/",
			}),
			content: Type.String({ description: "Markdown content to write" }),
			mode: Type.Optional(
				Type.String({
					description: '"write" to create/overwrite (default), or "append" to add to existing file',
				}),
			),
		}),

		async execute(_toolCallId, params, _signal, _onUpdate, ctx) {
			const { filename, content, mode = "write" } = params as {
				filename: string;
				content: string;
				mode?: string;
			};

			const notesDir = path.join(ctx.cwd, "notes");
			fs.mkdirSync(notesDir, { recursive: true });

			// Sanitize: only allow simple filenames (no path traversal)
			const safeName = path.basename(filename);
			const filePath = path.join(notesDir, safeName);

			if (mode === "append" && fs.existsSync(filePath)) {
				fs.appendFileSync(filePath, "\n\n" + content, "utf8");
			} else {
				fs.writeFileSync(filePath, content, "utf8");
			}

			const stat = fs.statSync(filePath);

			return {
				content: [
					{
						type: "text",
						text: `Note saved to notes/${safeName} (${formatSize(stat.size)})`,
					},
				],
				details: {
					filename: safeName,
					mode,
					filePath,
					bytesWritten: stat.size,
				} as SaveNoteDetails,
			};
		},

		renderCall(args, theme) {
			let text = theme.fg("toolTitle", theme.bold("save_note "));
			text += theme.fg("accent", args.filename);
			if (args.mode === "append") text += theme.fg("muted", " (append)");
			return new Text(text, 0, 0);
		},

		renderResult(result, { isPartial }, theme) {
			if (isPartial) return new Text(theme.fg("warning", "Saving..."), 0, 0);
			const details = result.details as SaveNoteDetails | undefined;
			let text = theme.fg("success", "✓ Saved ");
			text += theme.fg("accent", `notes/${details?.filename ?? ""}`);
			text += theme.fg("muted", ` (${formatSize(details?.bytesWritten ?? 0)})`);
			return new Text(text, 0, 0);
		},
	});

	// Notify on startup
	pi.on("session_start", async (_event, ctx) => {
		const hasBrave = !!process.env.BRAVE_API_KEY;
		const searchLabel = hasBrave ? "Brave Search" : "DuckDuckGo (set BRAVE_API_KEY for better results)";
		ctx.ui.notify(`Research tools loaded · Search: ${searchLabel}`, "info");
	});
}
