import asyncio
import json
import logging
import os

from backend.extractor.api_extractor import extract_apis
from backend.extractor.chunker import chunk_markdown
from backend.mcp_generator.generator import create_mcp_zip, generate_mcp_server_code
from backend.parser.content_parser import clean_html, html_to_markdown
from backend.scraper.playwright_scraper import DocsScraper
from backend.utils.models import DownloadLinks, ProcessRequest, ProcessResponse
from backend.utils.storage import GENERATED_DIR, get_file_path


LOGGER = logging.getLogger(__name__)


async def run_pipeline(payload: ProcessRequest) -> ProcessResponse:
    GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    LOGGER.info("Starting Doc2MCP pipeline for %s", payload.url)

    api_key = (payload.firecrawl_api_key or os.getenv("FIRECRAWL_API_KEY") or "").strip()
    if not api_key:
        raise ValueError("Provide a Firecrawl API key in the form or set FIRECRAWL_API_KEY.")

    scraper = DocsScraper(max_pages=payload.max_pages)
    pages = await scraper.crawl(str(payload.url).rstrip("/"), payload.depth, api_key)
    LOGGER.info("Scraped %s pages", len(pages))

    parsed_pages: list[dict] = []
    all_chunks: list[str] = []

    LOGGER.info("Parsing pages")
    for page in pages:
        if page.html:
            cleaned_html = await asyncio.to_thread(clean_html, page.html)
            markdown = await asyncio.to_thread(html_to_markdown, cleaned_html)
        else:
            cleaned_html = ""
            markdown = page.markdown.strip()
        if not markdown.strip():
            continue
        chunks = await asyncio.to_thread(chunk_markdown, markdown)
        parsed_pages.append(
            {
                "url": page.url,
                "title": page.title,
                "html": cleaned_html,
                "markdown": markdown,
                "chunks": chunks,
            }
        )
        all_chunks.extend(chunks)

    if not parsed_pages:
        raise ValueError("No usable documentation content was found after parsing.")

    LOGGER.info("Extracting APIs from %s chunks", len(all_chunks))
    apis = await asyncio.to_thread(extract_apis, all_chunks)

    if not apis:
        LOGGER.info("No explicit APIs found; generating fallback tool from page metadata")
        apis = [
            {
                "name": "search_docs",
                "endpoint": None,
                "method": None,
                "description": "Fallback tool generated because no API signatures were detected.",
                "parameters": {"query": "string"},
                "example": None,
                "source_type": "fallback",
            }
        ]

    LOGGER.info("Generating MCP server for %s tools", len(apis))
    server_code = await asyncio.to_thread(generate_mcp_server_code, apis)

    output_payload = {
        "source_url": str(payload.url),
        "pages_scraped": len(parsed_pages),
        "apis_extracted": len(apis),
        "pages": parsed_pages,
        "apis": apis,
    }

    json_path = get_file_path("json")
    zip_path = get_file_path("mcp_server")
    json_path.write_text(json.dumps(output_payload, indent=2), encoding="utf-8")
    await asyncio.to_thread(create_mcp_zip, server_code, apis, zip_path)

    return ProcessResponse(
        status="success",
        pages_scraped=len(parsed_pages),
        apis_extracted=len(apis),
        download_links=DownloadLinks(
            json_url="/download/json",
            mcp_server="/download/mcp_server",
        ),
    )
