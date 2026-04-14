"""
Extractor module: converts parsed markdown pages into MCP tool descriptors.

Strategy (in priority order per page):
1. Section extraction  — every ## / ### heading becomes a tool whose body
   is the markdown content of that section.  This works for any docs site.
2. HTTP endpoint bonus — additionally scan for REST-style patterns such as
   `GET /path` and add them as typed endpoint tools (for API-reference pages).
3. Full-page fallback  — if a page has no headings and no endpoints, treat
   the whole page as a single knowledge tool.
"""

import logging
import re

logger = logging.getLogger(__name__)

# ── REST endpoint pattern (bonus scan) ───────────────────────────────────────
_HTTP_RE = re.compile(
    r"(?:^|[\s`*_])(GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\s+(/[\w/\-\{\}\.?=&#%:]+)",
    re.IGNORECASE | re.MULTILINE,
)

_CODE_BLOCK_RE = re.compile(
    r"```(?:[a-z]*)?\s*\n(.*?)```",
    re.DOTALL | re.IGNORECASE,
)

_PARAM_RE = re.compile(
    r"-\s+[`*\"']?(\w+)[`*\"']?\s*(?:\(([^)]*)\))?[:\s-]+(.{0,150})",
    re.MULTILINE,
)


# ── Helpers ──────────────────────────────────────────────────────────────────

def _slugify(text: str) -> str:
    """Convert arbitrary text into a valid Python snake_case identifier."""
    slug = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return slug or "doc_section"


def _extract_sections(markdown: str) -> list[tuple[str, str]]:
    """
    Split markdown into (heading, body) pairs on ## and ### boundaries.

    Returns list of (heading_text, body_text) tuples.
    If no headings found, returns [('' , full_markdown)].
    """
    # Split at every ## or ### heading (keep the heading as section start)
    parts = re.split(r"(?m)^(?=#{2,3} )", markdown)
    sections: list[tuple[str, str]] = []

    for part in parts:
        part = part.strip()
        if not part:
            continue
        first_line_end = part.find("\n")
        if first_line_end == -1:
            # Only a heading, no body
            heading = re.sub(r"^#{1,6}\s*", "", part).strip()
            sections.append((heading, ""))
        else:
            heading_raw = part[:first_line_end].strip()
            heading = re.sub(r"^#{1,6}\s*", "", heading_raw).strip()
            body = part[first_line_end:].strip()
            if heading or body:
                sections.append((heading, body))

    if not sections:
        # No ## headings — treat the whole page as one section
        # Try to find a # h1 heading as the name
        h1 = re.search(r"(?m)^#\s+(.+)$", markdown)
        name = h1.group(1).strip() if h1 else ""
        sections.append((name, markdown.strip()))

    return sections


def _extract_params(text: str) -> dict[str, str]:
    """Pull name→type from parameter list markdown."""
    params: dict[str, str] = {}
    for m in _PARAM_RE.finditer(text):
        name, ptype, desc = m.group(1), m.group(2) or "", m.group(3).strip()
        params[name] = ptype.strip() if ptype.strip() else desc[:60]
    return params


def _first_code_block(text: str) -> str | None:
    m = _CODE_BLOCK_RE.search(text)
    return m.group(1).strip() if m else None


def _page_title_from_url(url: str) -> str:
    """Extract a human-readable title from a URL path."""
    path = url.rstrip("/").split("/")[-1] or url.split("/")[-2] if "/" in url else url
    return re.sub(r"[-_]+", " ", path).strip().title()


# ── Public API ────────────────────────────────────────────────────────────────

def extract_apis(pages: list[dict]) -> list[dict]:
    """
    Iterate over parsed pages and extract MCP tool descriptors.

    Each ## / ### section in the scraped markdown becomes a tool that returns
    that section's content.  Additionally, any HTTP REST endpoints found are
    extracted as typed endpoint tools.

    Args:
        pages: List of dicts with keys ``url``, ``markdown``, ``chunks``.

    Returns:
        De-duplicated list of tool descriptor dicts.
    """
    seen_keys: set[str] = set()
    apis: list[dict] = []

    for page in pages:
        markdown: str = page.get("markdown", "")
        page_url: str = page.get("url", "")

        if not markdown.strip():
            logger.debug(f"Skipping empty page: {page_url}")
            continue

        # ── 1. Section-based extraction ───────────────────────────────────────
        sections = _extract_sections(markdown)
        for heading, body in sections:
            # Skip trivially empty or navigation-only sections
            if len(body.split()) < 5 and not heading:
                continue

            name = heading or _page_title_from_url(page_url)
            slug = _slugify(name)

            # Disambiguate duplicates
            key = f"section:{slug}"
            if key in seen_keys:
                suffix = 2
                while f"section:{slug}_{suffix}" in seen_keys:
                    suffix += 1
                slug = f"{slug}_{suffix}"
                key = f"section:{slug}"
            seen_keys.add(key)

            # Merge heading + body as content
            content = f"## {heading}\n\n{body}".strip() if heading else body

            # Short one-liner description: first non-empty, non-heading line
            desc_line = ""
            for line in body.splitlines():
                line = line.strip()
                if line and not line.startswith("#") and not line.startswith("|"):
                    desc_line = line[:200]
                    break

            apis.append({
                "name": slug,
                "display_name": name,
                "type": "doc_section",
                "description": desc_line or name,
                "content": content,
                "parameters": {},
                "endpoint": None,
                "method": None,
                "example": _first_code_block(body),
                "source_url": page_url,
            })
            logger.debug(f"Section tool: {slug} ({len(content)} chars)")

        # ── 2. HTTP endpoint bonus scan ───────────────────────────────────────
        for m in _HTTP_RE.finditer(markdown):
            method = m.group(1).upper()
            endpoint = m.group(2).rstrip(".,;:")
            key = f"http:{method}:{endpoint}"
            if key in seen_keys:
                continue
            seen_keys.add(key)

            slug = _slugify(f"{method}_{endpoint.replace('/', '_')}")
            after = markdown[m.end():m.end() + 300]
            desc_m = re.search(r"[A-Z].{10,200}(?:\.|$)", after)
            description = desc_m.group(0).strip() if desc_m else f"{method} {endpoint}"

            apis.append({
                "name": slug,
                "display_name": f"{method} {endpoint}",
                "type": "http_endpoint",
                "description": description,
                "content": None,
                "parameters": _extract_params(markdown[max(0, m.start()-200):m.end()+300]),
                "endpoint": endpoint,
                "method": method,
                "example": _first_code_block(markdown[max(0, m.start()-100):m.end()+500]),
                "source_url": page_url,
            })
            logger.debug(f"HTTP tool: {method} {endpoint}")

    logger.info(f"Extracted {len(apis)} tool entries from {len(pages)} pages")
    return apis
