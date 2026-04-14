"""
Doc2MCP — FastAPI application entry point.

Pipeline (5 steps):
  1. Scrape    — Firecrawl crawls the documentation site
  2. Parse     — HTML → Markdown (or use Firecrawl's pre-built markdown)
  3. LLM Extract — Nebius LLM extracts structured tools from chunks
  4. RAG Index — FAISS index built from chunks for search_docs tool
  5. Generate  — Multi-file MCP project bundled into a ZIP
"""

import logging
import os
import sys
from urllib.parse import urlparse

# Load .env if present (FIRECRAWL_API_KEY, NEBIUS_API_KEY, etc.)
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.scraper.scraper import scrape_docs
from backend.parser.parser import parse_page
from backend.utils.chunker import chunk_markdown
from backend.extractor.llm_extractor import extract_apis_llm
from backend.extractor.deduplicator import deduplicate_tools
from backend.rag.rag_store import build_index, make_search_tool_descriptor
from backend.mcp_generator.generator import generate_mcp_code, bundle_zip
from backend.utils.file_manager import ensure_output_dir, save_json, get_output_path

# ── Logging ───────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

# ── App setup ─────────────────────────────────────────────────────────────────

BASE_DIR      = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATES_DIR = os.path.join(BASE_DIR, "frontend", "templates")
STATIC_DIR    = os.path.join(BASE_DIR, "frontend", "static")
OUTPUT_DIR    = os.path.join(BASE_DIR, "output")

app = FastAPI(
    title="Doc2MCP",
    version="2.0.0",
    description="Convert documentation websites into intelligent MCP servers.",
)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
templates = Jinja2Templates(directory=TEMPLATES_DIR)

# ── Request / Response models ─────────────────────────────────────────────────

class ProcessRequest(BaseModel):
    url: str
    depth: int = 2
    max_pages: int = 20
    auth_type: str = "auto"          # auto | bearer | api_key | none
    strict_mode: bool = False        # True = only confirmed HTTP endpoints


class DownloadLinks(BaseModel):
    json_file: str
    mcp_server: str


class ProcessResponse(BaseModel):
    status: str
    pages_scraped: int
    apis_extracted: int
    base_url: str
    auth_type: str
    download_links: DownloadLinks

# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/process", response_model=ProcessResponse)
async def process(req: ProcessRequest):
    parsed_url = urlparse(req.url)
    if parsed_url.scheme not in ("http", "https") or not parsed_url.netloc:
        raise HTTPException(status_code=422, detail="Invalid URL. Must start with http:// or https://")

    depth     = max(1, min(req.depth, 5))
    max_pages = max(1, min(req.max_pages, 100))

    logger.info(f"Processing: {req.url} | depth={depth} | max_pages={max_pages} | auth={req.auth_type}")

    # ── Step 1: Scrape ────────────────────────────────────────────────────────
    logger.info("Step 1/5 — Scraping...")
    try:
        raw_pages = await scrape_docs(req.url, depth=depth, max_pages=max_pages)
    except Exception as exc:
        logger.error(f"Scraping failed: {exc}")
        raise HTTPException(status_code=500, detail=f"Scraping failed: {exc}")

    if not raw_pages:
        raise HTTPException(status_code=422, detail="No pages could be scraped from the provided URL.")

    # ── Step 2: Parse ─────────────────────────────────────────────────────────
    logger.info("Step 2/5 — Parsing HTML → Markdown...")
    parsed_pages: list[dict] = []
    for page in raw_pages:
        # Use Firecrawl's pre-built markdown when available (much cleaner)
        markdown = page.get("markdown") or parse_page(page.get("html", ""), url=page["url"])
        chunks   = chunk_markdown(markdown)
        parsed_pages.append({
            "url":      page["url"],
            "markdown": markdown,
            "chunks":   chunks,
        })

    # ── Step 3: LLM Extraction ────────────────────────────────────────────────
    logger.info("Step 3/5 — LLM extraction...")
    try:
        tools, base_url, auth = await extract_apis_llm(parsed_pages)
    except Exception as exc:
        logger.error(f"LLM extraction failed: {exc}")
        raise HTTPException(status_code=500, detail=f"LLM extraction failed: {exc}")

    # Override auth type if user specified
    if req.auth_type != "auto":
        auth = {**auth, "type": req.auth_type}

    # Strict mode: keep only HTTP endpoint tools
    if req.strict_mode:
        tools = [t for t in tools if t.get("type") == "http_endpoint"]

    # Semantic deduplication
    tools = deduplicate_tools(tools)

    if not tools:
        raise HTTPException(
            status_code=422,
            detail="No tools could be extracted from the provided documentation."
        )

    # ── Step 4: RAG Index ─────────────────────────────────────────────────────
    logger.info("Step 4/5 — Building RAG index...")
    try:
        rag_info = build_index(parsed_pages)
    except Exception as exc:
        logger.warning(f"RAG index failed (non-fatal): {exc}")
        rag_info = {"mode": "keyword", "chunks": [], "index_b64": ""}

    # Append search_docs tool descriptor
    tools.append(make_search_tool_descriptor(rag_info))

    # ── Step 5: Generate MCP Project ──────────────────────────────────────────
    logger.info("Step 5/5 — Generating MCP server project...")
    domain      = parsed_url.netloc.replace(".", "_").replace("-", "_")
    server_name = f"{domain}_MCPServer"

    project_files = generate_mcp_code(
        apis=tools,
        server_name=server_name,
        base_url=base_url,
        auth=auth,
        rag_info=rag_info,
    )

    ensure_output_dir()
    save_json(tools, "extracted_apis.json")
    bundle_zip(project_files, tools, OUTPUT_DIR)

    logger.info(f"Done — pages={len(raw_pages)}, tools={len(tools)}, base_url={base_url!r}")

    return ProcessResponse(
        status="success",
        pages_scraped=len(raw_pages),
        apis_extracted=len(tools),
        base_url=base_url or "(auto-detected in generated config.py)",
        auth_type=auth.get("type", "none"),
        download_links=DownloadLinks(
            json_file="/download/json",
            mcp_server="/download/mcp_server",
        ),
    )


@app.get("/download/{file_type}")
async def download(file_type: str):
    if file_type == "json":
        path     = get_output_path("extracted_apis.json")
        media    = "application/json"
        filename = "extracted_apis.json"
    elif file_type == "mcp_server":
        path     = get_output_path("mcp_server.zip")
        media    = "application/zip"
        filename = "mcp_server.zip"
    else:
        raise HTTPException(status_code=404, detail="Unknown file type.")

    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="File not found. Run /process first.")

    return FileResponse(path, media_type=media, filename=filename)
