import asyncio
import logging
from dataclasses import dataclass
from typing import Any
from urllib.parse import urljoin

import httpx


LOGGER = logging.getLogger(__name__)


@dataclass
class ScrapedPage:
    url: str
    title: str
    html: str
    markdown: str


class DocsScraper:
    def __init__(self, max_pages: int = 20, timeout_ms: int = 30000) -> None:
        self.max_pages = max_pages
        self.timeout_ms = timeout_ms
        self.base_url = "https://api.firecrawl.dev"

    async def crawl(self, start_url: str, depth: int, api_key: str) -> list[ScrapedPage]:
        if not api_key.strip():
            raise ValueError("A Firecrawl API key is required to scrape content.")

        headers = {
            "Authorization": f"Bearer {api_key.strip()}",
            "Content-Type": "application/json",
        }
        payload = {
            "url": start_url,
            "limit": self.max_pages,
            "maxDiscoveryDepth": depth,
            "allowExternalLinks": False,
            "allowSubdomains": False,
            "crawlEntireDomain": True,
            "scrapeOptions": {
                "formats": ["markdown", "html", "links"],
                "onlyMainContent": True,
                "timeout": self.timeout_ms,
                "removeBase64Images": True,
                "blockAds": True,
            },
        }

        async with httpx.AsyncClient(timeout=60.0) as client:
            try:
                response = await client.post(f"{self.base_url}/v2/crawl", headers=headers, json=payload)
                response.raise_for_status()
                crawl_data = response.json()
                crawl_id = crawl_data.get("id")
                if not crawl_id:
                    raise ValueError("Firecrawl did not return a crawl id.")

                LOGGER.info("Started Firecrawl crawl %s for %s", crawl_id, start_url)
                result = await self._poll_crawl(client, headers, crawl_id)
                pages = await self._extract_pages(client, headers, result)
                if not pages:
                    raise ValueError("Firecrawl finished but returned no pages.")
                return pages[: self.max_pages]
            except httpx.HTTPStatusError as exc:
                message = exc.response.text or str(exc)
                raise ValueError(f"Firecrawl request failed: {message}") from exc
            except httpx.HTTPError as exc:
                raise ValueError(f"Firecrawl connection failed: {exc}") from exc

    async def _poll_crawl(
        self,
        client: httpx.AsyncClient,
        headers: dict[str, str],
        crawl_id: str,
    ) -> dict[str, Any]:
        max_attempts = 60
        for attempt in range(max_attempts):
            response = await client.get(f"{self.base_url}/v2/crawl/{crawl_id}", headers=headers)
            response.raise_for_status()
            payload = response.json()
            status = str(payload.get("status", "")).lower()
            LOGGER.info("Firecrawl status for %s: %s", crawl_id, status)
            if status in {"completed", "done", "success"}:
                return payload
            if status in {"failed", "cancelled", "error"}:
                message = payload.get("error") or payload.get("message") or "Firecrawl crawl failed."
                raise ValueError(str(message))
            await asyncio.sleep(2)
        raise TimeoutError("Firecrawl crawl did not finish in time.")

    async def _extract_pages(
        self,
        client: httpx.AsyncClient,
        headers: dict[str, str],
        payload: dict[str, Any],
    ) -> list[ScrapedPage]:
        pages: list[ScrapedPage] = []
        for item in payload.get("data", []):
            page = self._to_page(item)
            if page:
                pages.append(page)
        next_url = payload.get("next")

        while next_url and len(pages) < self.max_pages:
            response = await self._fetch_next_page(client, headers, next_url)
            next_payload = response.json()
            for item in next_payload.get("data", []):
                page = self._to_page(item)
                if page:
                    pages.append(page)
            next_url = next_payload.get("next")

        return pages

    async def _fetch_next_page(
        self,
        client: httpx.AsyncClient,
        headers: dict[str, str],
        next_url: str,
    ) -> httpx.Response:
        absolute_url = next_url if next_url.startswith("http") else urljoin(self.base_url, next_url)
        response = await client.get(absolute_url, headers=headers)
        response.raise_for_status()
        return response

    def _to_page(self, item: dict[str, Any]) -> ScrapedPage | None:
        metadata = item.get("metadata") or {}
        url = metadata.get("sourceURL") or item.get("url")
        markdown = item.get("markdown") or ""
        html = item.get("html") or ""
        if not url or not (markdown or html):
            return None
        return ScrapedPage(
            url=url,
            title=metadata.get("title") or url,
            html=html,
            markdown=markdown,
        )
