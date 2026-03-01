"""
Notion writer: converts a markdown synthesis document into a Notion page.
Uses the official notion-client library.
"""
import logging
import re
from pathlib import Path

from notion_client import Client

from src.utils import config, markdown

log = logging.getLogger(__name__)


def _md_to_notion_blocks(md: str) -> list[dict]:
    """
    Convert a markdown string into a list of Notion block objects.
    Handles: h1/h2/h3, bullet lists, paragraphs, horizontal rules, bold/italic inline.
    """
    blocks = []
    lines = md.splitlines()
    i = 0

    while i < len(lines):
        line = lines[i]

        # Blank line → skip
        if not line.strip():
            i += 1
            continue

        # Horizontal rule
        if re.match(r"^-{3,}$", line.strip()):
            blocks.append({"object": "block", "type": "divider", "divider": {}})
            i += 1
            continue

        # Headings
        if line.startswith("### "):
            blocks.append(_heading(line[4:].strip(), 3))
            i += 1
            continue
        if line.startswith("## "):
            blocks.append(_heading(line[3:].strip(), 2))
            i += 1
            continue
        if line.startswith("# "):
            blocks.append(_heading(line[2:].strip(), 1))
            i += 1
            continue

        # Bullet list
        if line.startswith("- ") or line.startswith("* "):
            blocks.append(_bullet(line[2:].strip()))
            i += 1
            continue

        # Numbered list
        if re.match(r"^\d+\. ", line):
            text = re.sub(r"^\d+\. ", "", line)
            blocks.append(_numbered(text.strip()))
            i += 1
            continue

        # Default: paragraph
        blocks.append(_paragraph(line.strip()))
        i += 1

    return blocks


def _rich_text(text: str) -> list[dict]:
    """Wrap plain text in a Notion rich_text object (no inline parsing for now)."""
    return [{"type": "text", "text": {"content": text}}]


def _heading(text: str, level: int) -> dict:
    htype = f"heading_{level}"
    return {"object": "block", "type": htype, htype: {"rich_text": _rich_text(text)}}


def _paragraph(text: str) -> dict:
    return {"object": "block", "type": "paragraph", "paragraph": {"rich_text": _rich_text(text)}}


def _bullet(text: str) -> dict:
    return {"object": "block", "type": "bulleted_list_item", "bulleted_list_item": {"rich_text": _rich_text(text)}}


def _numbered(text: str) -> dict:
    return {"object": "block", "type": "numbered_list_item", "numbered_list_item": {"rich_text": _rich_text(text)}}


def push_to_notion(synthesis_path: Path, title: str) -> str:
    """
    Create a new Notion page under the configured parent page,
    populated with the synthesis markdown content.
    Returns the URL of the created page.
    """
    token = config.notion_token()
    parent_id = config.notion_page_id()
    client = Client(auth=token)

    md_content = markdown.read_md(synthesis_path)
    blocks = _md_to_notion_blocks(md_content)

    # Notion API limit: 100 blocks per request
    # Create the page first, then append blocks in batches
    page = client.pages.create(
        parent={"type": "database_id", "database_id": parent_id},
        properties={
            "Name": {
                "title": [{"type": "text", "text": {"content": title}}]
            }
        },
    )
    page_id = page["id"]

    # Append blocks in batches of 100
    for i in range(0, len(blocks), 100):
        batch = blocks[i : i + 100]
        client.blocks.children.append(block_id=page_id, children=batch)

    url = page.get("url", f"https://notion.so/{page_id.replace('-', '')}")
    log.info(f"[notion] Page created: {url}")
    return url
