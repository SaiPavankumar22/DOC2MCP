"""
LLM-based tool extractor for Doc2MCP.

Uses the Nebius LLM to semantically extract API tools, doc-section tools,
search tools, and workflow tools from markdown chunks.

Features:
- Parallel async chunk processing via asyncio.gather
- Auto base-URL detection
- Auth pattern detection (bearer / api_key / oauth / none)
- Tool classification
- JSON-structured output with pydantic-style dicts
- Graceful fallback to section-based extraction on failure
"""

import asyncio
import json
import logging
import re
from urllib.parse import urlparse

from backend.llm_client import get_client, MODEL, llm_available
from backend.extractor.extractor import extract_apis as section_extract_apis

logger = logging.getLogger(__name__)

# ── Prompt ────────────────────────────────────────────────────────────────────

_SYSTEM_PROMPT = """You are an expert API analyst and documentation engineer.
Your job is to read documentation markdown and extract structured tool definitions
for a Model Context Protocol (MCP) server.

Return ONLY valid JSON — no prose, no markdown fences, just raw JSON."""

_USER_PROMPT_TEMPLATE = """Analyse this documentation markdown and extract every useful tool.

SOURCE URL: {url}

MARKDOWN:
{markdown}

---

Return a JSON object with this exact schema:
{{
  "base_url": "<detected API base URL or empty string>",
  "auth": {{
    "type": "bearer|api_key|oauth|none",
    "header": "<header name, e.g. Authorization>",
    "scheme": "<e.g. Bearer, or empty>"
  }},
  "tools": [
    {{
      "name": "<snake_case function name>",
      "display_name": "<Human readable name>",
      "type": "http_endpoint|doc_tool|search_tool|workflow_tool",
      "description": "<one sentence description>",
      "endpoint": "<path like /users/{{id}} or null>",
      "method": "<GET|POST|PUT|PATCH|DELETE or null>",
      "parameters": [
        {{"name": "<param>", "type": "string|integer|boolean|array|object", "required": true, "description": "<desc>"}}
      ],
      "headers": {{}},
      "request_body": {{}},
      "response_schema": {{}},
      "example": "<brief usage example or null>",
      "content": "<for doc_tool: the relevant markdown content, else null>"
    }}
  ]
}}

Rules:
- name must be unique snake_case, e.g. create_review, get_user_by_id
- type = http_endpoint if there is a clear HTTP method + path
- type = doc_tool if it is a documentation concept with no HTTP call
- type = search_tool if it is about searching/querying
- type = workflow_tool if it describes a multi-step process
- base_url: detect from text (e.g. https://api.stripe.com). Leave empty if unclear.
- If no tools found, return {{"base_url": "", "auth": {{"type": "none"}}, "tools": []}}
"""

# ── Helpers ───────────────────────────────────────────────────────────────────

_JSON_FENCE_RE = re.compile(r"```(?:json)?\s*([\s\S]*?)```", re.IGNORECASE)


def _parse_llm_json(text: str) -> dict:
    """Extract and parse JSON from LLM response, handling code fences."""
    # Strip markdown fences if present
    fence = _JSON_FENCE_RE.search(text)
    if fence:
        text = fence.group(1)
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Try to extract the first {...} block
        brace_start = text.find("{")
        brace_end = text.rfind("}")
        if brace_start != -1 and brace_end != -1:
            try:
                return json.loads(text[brace_start:brace_end + 1])
            except json.JSONDecodeError:
                pass
    return {}


def _chunk_markdown(markdown: str, max_words: int = 3000) -> list[str]:
    """Split markdown into chunks of ~max_words to stay within context limits."""
    paragraphs = re.split(r"\n{2,}", markdown)
    chunks, current, count = [], [], 0
    for para in paragraphs:
        words = len(para.split())
        if count + words > max_words and current:
            chunks.append("\n\n".join(current))
            current, count = [], 0
        current.append(para)
        count += words
    if current:
        chunks.append("\n\n".join(current))
    return chunks or [markdown]


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_") or "tool"


# ── LLM call per chunk ────────────────────────────────────────────────────────

async def _extract_from_chunk(
    client,
    chunk: str,
    url: str,
    semaphore: asyncio.Semaphore,
) -> dict:
    """Call LLM on a single chunk; return parsed dict or {}."""
    async with semaphore:
        prompt = _USER_PROMPT_TEMPLATE.format(
            url=url,
            markdown=chunk[:12000],  # hard truncate for context safety
        )
        try:
            resp = await client.chat.completions.create(
                model=MODEL,
                messages=[
                    {"role": "system", "content": _SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.1,
                max_tokens=4096,
                response_format={"type": "json_object"},
            )
            raw = resp.choices[0].message.content or ""
            result = _parse_llm_json(raw)
            logger.debug(f"LLM chunk result: {len(result.get('tools', []))} tools")
            return result
        except Exception as exc:
            logger.warning(f"LLM chunk failed for {url}: {exc}")
            return {}


# ── Merge chunk results ───────────────────────────────────────────────────────

def _merge_results(chunk_results: list[dict], source_url: str) -> dict:
    """
    Merge multiple per-chunk LLM results into one canonical result dict.
    - base_url: first non-empty wins
    - auth: first non-none wins
    - tools: concatenated, name-deduped
    """
    base_url = ""
    auth = {"type": "none"}
    seen_names: set[str] = set()
    tools: list[dict] = []

    for result in chunk_results:
        if not result:
            continue
        if not base_url and result.get("base_url"):
            base_url = result["base_url"]
        if auth["type"] == "none" and result.get("auth", {}).get("type", "none") != "none":
            auth = result["auth"]
        for tool in result.get("tools", []):
            raw_name = tool.get("name") or "tool"
            name = _slugify(raw_name)
            if name in seen_names:
                continue
            seen_names.add(name)
            tool["name"] = name
            tool["source_url"] = source_url
            # Ensure required fields exist
            tool.setdefault("display_name", raw_name.replace("_", " ").title())
            tool.setdefault("type", "doc_tool")
            tool.setdefault("description", tool.get("display_name", name))
            tool.setdefault("endpoint", None)
            tool.setdefault("method", None)
            tool.setdefault("parameters", [])
            tool.setdefault("headers", {})
            tool.setdefault("request_body", {})
            tool.setdefault("response_schema", {})
            tool.setdefault("example", None)
            tool.setdefault("content", None)
            tools.append(tool)

    return {"base_url": base_url, "auth": auth, "tools": tools}


# ── Public API ────────────────────────────────────────────────────────────────

async def extract_apis_llm(
    pages: list[dict],
    max_concurrent: int = 5,
) -> tuple[list[dict], str, dict]:
    """
    LLM-powered tool extraction over all pages.

    Returns:
        (tools_list, detected_base_url, detected_auth)

    Falls back to section-based extraction if LLM is unavailable or all
    chunks fail.
    """
    if not llm_available():
        logger.warning("NEBIUS_API_KEY not set — falling back to section extractor")
        return section_extract_apis(pages), "", {"type": "none"}

    client = get_client()
    semaphore = asyncio.Semaphore(max_concurrent)

    # Build tasks: (chunk, page_url) pairs
    tasks = []
    for page in pages:
        markdown = page.get("markdown", "")
        url = page.get("url", "")
        if not markdown.strip():
            continue
        for chunk in _chunk_markdown(markdown):
            tasks.append(_extract_from_chunk(client, chunk, url, semaphore))

    if not tasks:
        return [], "", {"type": "none"}

    logger.info(f"LLM extraction: processing {len(tasks)} chunks across {len(pages)} pages")
    chunk_results = await asyncio.gather(*tasks, return_exceptions=True)

    # Filter out exceptions
    valid_results = [r for r in chunk_results if isinstance(r, dict)]
    failed = len(chunk_results) - len(valid_results)
    if failed:
        logger.warning(f"{failed} LLM chunk(s) failed")

    # Determine overall source URL from first page
    source_url = pages[0]["url"] if pages else ""
    merged = _merge_results(valid_results, source_url)

    tools = merged["tools"]
    base_url = merged["base_url"]
    auth = merged["auth"]

    # If LLM returned nothing, fall back to section extractor
    if not tools:
        logger.warning("LLM returned no tools — falling back to section extractor")
        tools = section_extract_apis(pages)

    logger.info(f"LLM extraction complete: {len(tools)} tools, base_url={base_url!r}, auth={auth['type']}")
    return tools, base_url, auth
