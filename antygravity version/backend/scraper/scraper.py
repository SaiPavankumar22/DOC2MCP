"""
Scraper module: uses Firecrawl to crawl documentation pages.

Firecrawl handles JavaScript-rendered pages server-side and returns
clean markdown + HTML, so no local browser / Playwright is needed.
"""

import logging
import os
from urllib.parse import urlparse

import httpx

logger = logging.getLogger(__name__)

FIRECRAWL_API_BASE = "https://api.firecrawl.dev/v1"


async def scrape_docs(url: str, depth: int = 2, max_pages: int = 20) -> list[dict]:
    """
    Crawl a documentation site starting from `url` using Firecrawl.

    Args:
        url:       The starting URL.
        depth:     Maximum link depth to follow (passed to Firecrawl).
        max_pages: Hard cap on total pages collected.

    Returns:
        List of dicts with keys ``url`` and ``html``.
    """
    api_key = os.environ.get("FIRECRAWL_API_KEY", "")
    if not api_key:
        raise ValueError(
            "FIRECRAWL_API_KEY environment variable is not set. "
            "Please set it before starting the server."
        )

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    # ── Use Firecrawl /crawl endpoint ─────────────────────────────────────────
    payload = {
        "url": url,
        "maxDepth": depth,
        "limit": max_pages,
        "scrapeOptions": {
            "formats": ["html", "markdown"],
        },
    }

    async with httpx.AsyncClient(timeout=120.0) as client:
        logger.info(f"Submitting crawl job to Firecrawl: {url}")
        resp = await client.post(
            f"{FIRECRAWL_API_BASE}/crawl",
            headers=headers,
            json=payload,
        )

        if resp.status_code != 200:
            raise RuntimeError(
                f"Firecrawl /crawl returned {resp.status_code}: {resp.text}"
            )

        data = resp.json()
        job_id = data.get("id")
        if not job_id:
            raise RuntimeError(f"Firecrawl did not return a job id: {data}")

        logger.info(f"Crawl job submitted. id={job_id}. Polling for results...")

        # ── Poll until done ───────────────────────────────────────────────────
        import asyncio
        while True:
            await asyncio.sleep(3)
            poll = await client.get(
                f"{FIRECRAWL_API_BASE}/crawl/{job_id}",
                headers=headers,
            )
            if poll.status_code != 200:
                raise RuntimeError(
                    f"Firecrawl poll returned {poll.status_code}: {poll.text}"
                )
            poll_data = poll.json()
            status = poll_data.get("status", "")
            logger.info(f"Crawl status: {status} | pages so far: {poll_data.get('completed', 0)}")

            if status == "completed":
                pages_raw = poll_data.get("data", [])
                break
            elif status in ("failed", "cancelled"):
                raise RuntimeError(f"Firecrawl crawl {status}: {poll_data}")
            # else: scraping / queued — keep polling

    results: list[dict] = []
    for page in pages_raw[:max_pages]:
        meta = page.get("metadata", {})
        page_url = meta.get("sourceURL") or meta.get("url") or url
        html = page.get("html", "") or ""
        # Firecrawl also provides clean markdown — store it for the parser
        markdown = page.get("markdown", "")
        results.append({"url": page_url, "html": html, "markdown": markdown})

    logger.info(f"Scraping complete. Pages collected: {len(results)}")
    return results
