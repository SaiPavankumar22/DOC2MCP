"""
Parser module: clean HTML with BeautifulSoup, then convert to Markdown.
"""

import logging

from bs4 import BeautifulSoup
from markdownify import markdownify as md

logger = logging.getLogger(__name__)

# Tags that never contribute useful content
_STRIP_TAGS = [
    "script", "style", "nav", "footer", "aside",
    "header", "noscript", "svg", "form", "button",
    "iframe", "figure",
]


def parse_page(html: str, url: str = "") -> str:
    """
    Clean a raw HTML page and return its content as Markdown.

    Args:
        html: Raw HTML string.
        url:  Source URL (used only for logging).

    Returns:
        Markdown string (may be empty if no content found).
    """
    soup = BeautifulSoup(html, "lxml")

    # Strip unwanted elements
    for tag in _STRIP_TAGS:
        for el in soup.find_all(tag):
            el.decompose()

    # Remove elements with common non-content class/id patterns
    for el in soup.find_all(True, {"class": lambda c: c and any(
        kw in " ".join(c).lower()
        for kw in ("sidebar", "toc", "breadcrumb", "cookie", "banner", "advertisement", "menu")
    )}):
        el.decompose()

    # Prefer <main>, then <article>, then <div class="content">, finally <body>
    content = (
        soup.find("main")
        or soup.find("article")
        or soup.find("div", {"class": lambda c: c and "content" in " ".join(c).lower()})
        or soup.find("body")
    )

    if content is None:
        logger.warning(f"No content found for {url}")
        return ""

    # Convert to markdown
    try:
        markdown = md(
            str(content),
            heading_style="ATX",
            bullets="-",
            code_language="",
            strip=["a"],           # strip anchor tags but keep their text
        )
    except Exception as exc:
        logger.error(f"markdownify failed for {url}: {exc}")
        return ""

    # Clean up excessive blank lines
    lines = markdown.splitlines()
    cleaned: list[str] = []
    prev_blank = False
    for line in lines:
        is_blank = line.strip() == ""
        if is_blank and prev_blank:
            continue
        cleaned.append(line)
        prev_blank = is_blank

    result = "\n".join(cleaned).strip()
    logger.debug(f"Parsed {url}: {len(result)} chars of Markdown")
    return result
