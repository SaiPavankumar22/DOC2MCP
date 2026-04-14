import os
import uuid
import logging
import zipfile
import asyncio
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, HttpUrl
import shutil

from scraper.crawler import scrape_documentation
from parser.content_parser import parse_pages
from extractor.api_extractor import extract_apis_from_pages
from mcp_generator.server_generator import (
    generate_mcp_server,
    save_json_output,
    save_mcp_server,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Doc2MCP", description="Convert documentation websites into MCP servers"
)

BASE_DIR = Path(__file__).parent.parent
OUTPUT_DIR = BASE_DIR / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

templates = Jinja2Templates(directory=str(BASE_DIR / "frontend" / "templates"))


class ProcessRequest(BaseModel):
    url: str
    depth: int = 2
    max_pages: int = 20


class ProcessResponse(BaseModel):
    status: str
    pages_scraped: int
    apis_extracted: int
    download_links: dict


jobs = {}


async def process_documentation(session_id: str, url: str, depth: int, max_pages: int):
    try:
        logger.info(f"Starting processing for {url}")

        jobs[session_id] = {
            "status": "scraping",
            "progress": "Scraping documentation pages...",
            "pages_scraped": 0,
            "apis_extracted": 0,
        }

        scraped_pages = await scrape_documentation(
            url, depth=depth, max_pages=max_pages
        )

        jobs[session_id]["progress"] = "Parsing content..."
        jobs[session_id]["pages_scraped"] = len(scraped_pages)

        parsed_pages = parse_pages(scraped_pages)

        jobs[session_id]["progress"] = "Extracting APIs..."

        apis = extract_apis_from_pages(parsed_pages)

        jobs[session_id]["progress"] = "Generating MCP server..."
        jobs[session_id]["apis_extracted"] = len(apis)

        session_dir = OUTPUT_DIR / session_id
        session_dir.mkdir(exist_ok=True)

        json_path = session_dir / "apis.json"
        mcp_path = session_dir / "mcp_server.py"

        save_json_output(apis, str(json_path))

        mcp_code = generate_mcp_server(apis, f"MCP_Server_{session_id[:8]}")
        save_mcp_server(mcp_code, str(mcp_path))

        zip_path = session_dir / "mcp_server.zip"
        with zipfile.ZipFile(str(zip_path), "w", zipfile.ZIP_DEFLATED) as zipf:
            zipf.write(str(json_path), "apis.json")
            zipf.write(str(mcp_path), "mcp_server.py")

        jobs[session_id]["status"] = "completed"
        jobs[session_id]["progress"] = "Completed!"
        jobs[session_id]["json_path"] = str(json_path)
        jobs[session_id]["zip_path"] = str(zip_path)

        logger.info(f"Processing complete for {session_id}")

    except Exception as e:
        logger.error(f"Error processing documentation: {e}")
        jobs[session_id]["status"] = "failed"
        jobs[session_id]["error"] = str(e)


@app.get("/", response_class=HTMLResponse)
async def root():
    index_path = BASE_DIR / "frontend" / "templates" / "index.html"
    with open(index_path, "r", encoding="utf-8") as f:
        return f.read()


@app.post("/process", response_model=ProcessResponse)
async def process(request: ProcessRequest, background_tasks: BackgroundTasks):
    if not request.url.startswith(("http://", "https://")):
        raise HTTPException(
            status_code=400, detail="Invalid URL. Must start with http:// or https://"
        )

    session_id = str(uuid.uuid4())

    background_tasks.add_task(
        process_documentation, session_id, request.url, request.depth, request.max_pages
    )

    return ProcessResponse(
        status="processing",
        pages_scraped=0,
        apis_extracted=0,
        download_links={
            "json": f"/download/{session_id}/json",
            "mcp_server": f"/download/{session_id}/zip",
        },
    )


@app.get("/status/{session_id}")
async def get_status(session_id: str):
    if session_id not in jobs:
        raise HTTPException(status_code=404, detail="Session not found")

    return jobs[session_id]


@app.get("/download/{session_id}/{file_type}")
async def download_file(session_id: str, file_type: str):
    if session_id not in jobs:
        raise HTTPException(status_code=404, detail="Session not found")

    job = jobs[session_id]

    if job["status"] != "completed":
        raise HTTPException(status_code=400, detail="Processing not complete")

    if file_type == "json":
        file_path = job["json_path"]
        filename = "apis.json"
    elif file_type == "zip":
        file_path = job["zip_path"]
        filename = "mcp_server.zip"
    else:
        raise HTTPException(status_code=400, detail="Invalid file type")

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")

    return FileResponse(
        path=file_path, filename=filename, media_type="application/octet-stream"
    )


@app.delete("/cleanup/{session_id}")
async def cleanup_session(session_id: str):
    if session_id not in jobs:
        raise HTTPException(status_code=404, detail="Session not found")

    session_dir = OUTPUT_DIR / session_id
    if session_dir.exists():
        shutil.rmtree(session_dir)

    del jobs[session_id]

    return {"status": "cleaned"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
