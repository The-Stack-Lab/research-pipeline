"""
Markdown file helpers: read, write, and combine research files.
"""
from pathlib import Path
import datetime


def write_md(directory: Path, filename: str, content: str) -> Path:
    """Write markdown content to directory/filename. Returns the path."""
    path = directory / filename
    path.write_text(content, encoding="utf-8")
    return path


def read_md(path: Path) -> str:
    """Read a markdown file and return its content."""
    return path.read_text(encoding="utf-8")


def combine_mds(directory: Path, header: str = "") -> str:
    """
    Read all .md files in a directory and combine them into one string,
    separated by horizontal rules and file-name headers.
    """
    files = sorted(directory.glob("*.md"))
    if not files:
        return ""

    parts = []
    if header:
        parts.append(f"# {header}\n")

    for f in files:
        parts.append(f"---\n## Source: {f.name}\n")
        parts.append(read_md(f))

    return "\n\n".join(parts)


def timestamped_filename(prefix: str, ext: str = "md") -> str:
    """Return a filename like 'prefix_20250301_092502.md'."""
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"{prefix}_{ts}.{ext}"
