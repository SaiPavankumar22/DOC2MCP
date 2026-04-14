import asyncio
import logging
from typing import Dict, List, Set
from playwright.async_api import async_playwright, Page, Browser
from bs4 import BeautifulSoup
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.url_utils import (
    should_crawl,
    get_domain,
    normalize_url,
    extract_links,
    clean_url_params,
)

logger = logging.getLogger(__name__)


class DocumentationScraper:
    def __init__(self, max_pages: int = 20, depth: int = 2):
        self.max_pages = max_pages
        self.depth = depth
        self.browser: Browser = None
        self.playwright = None
        self.scraped_pages: Dict[str, str] = {}
        self.visited_urls: Set[str] = set()

    async def initialize(self):
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(headless=True)
        logger.info("Browser initialized")

    async def close(self):
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
        logger.info("Browser closed")

    async def fetch_page(self, page: Page, url: str) -> str:
        try:
            await page.goto(url, wait_until="networkidle", timeout=30000)
            await page.wait_for_timeout(1000)
            content = await page.content()
            return content
        except Exception as e:
            logger.error(f"Error fetching {url}: {e}")
            return ""

    async def scrape_page(self, url: str) -> tuple[str, List[str]]:
        context = await self.browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        )
        page = await context.new_page()

        try:
            content = await self.fetch_page(page, url)
            links = extract_links(content, url)
            await context.close()
            return content, links
        except Exception as e:
            logger.error(f"Error scraping {url}: {e}")
            await context.close()
            return "", []

    async def crawl(self, start_url: str) -> Dict[str, str]:
        logger.info(f"Starting crawl from: {start_url}")

        base_domain = get_domain(start_url)
        start_url = normalize_url(start_url)

        to_visit = [(start_url, 0)]

        while to_visit and len(self.scraped_pages) < self.max_pages:
            url, current_depth = to_visit.pop(0)
            url = clean_url_params(url)

            if url in self.visited_urls or current_depth > self.depth:
                continue

            self.visited_urls.add(url)
            logger.info(
                f"Scraping [{len(self.scraped_pages) + 1}/{self.max_pages}]: {url} (depth: {current_depth})"
            )

            content, links = await self.scrape_page(url)

            if content:
                self.scraped_pages[url] = content

                if current_depth < self.depth:
                    for link in links:
                        if (
                            should_crawl(link, base_domain)
                            and link not in self.visited_urls
                        ):
                            to_visit.append((link, current_depth + 1))

            await asyncio.sleep(0.5)

        logger.info(f"Crawl complete. Scraped {len(self.scraped_pages)} pages")
        return self.scraped_pages


async def scrape_documentation(
    url: str, depth: int = 2, max_pages: int = 20
) -> Dict[str, str]:
    scraper = DocumentationScraper(max_pages=max_pages, depth=depth)
    try:
        await scraper.initialize()
        pages = await scraper.crawl(url)
        return pages
    finally:
        await scraper.close()
