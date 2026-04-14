# Doc2MCP

Doc2MCP is a small FastAPI application that crawls a documentation site through Firecrawl, converts its content into markdown, extracts likely API/tool definitions, and generates a starter FastMCP server bundle you can download.

## Features

- FastAPI backend with async processing endpoints
- Bootstrap-based UI for kicking off jobs and downloading generated files
- Firecrawl-backed crawler with depth control and page limits
- BeautifulSoup cleanup and markdown conversion with `markdownify`
- Markdown chunking and heuristic API extraction
- Generated JSON output and downloadable MCP ZIP bundle

## Project Structure

```text
backend/
  main.py
  scraper/
  parser/
  extractor/
  mcp_generator/
  utils/
frontend/
  templates/
  static/
generated/
requirements.txt
```

## Run Locally

1. Create and activate a Python virtual environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Start the app:

```bash
uvicorn backend.main:app --reload
```

4. Open [http://127.0.0.1:8000](http://127.0.0.1:8000)

## Notes

- Generated files are written to the `generated/` folder.
- You can provide the Firecrawl API key in the UI or by setting `FIRECRAWL_API_KEY`.
- The extractor is heuristic-based, so results are intentionally simple and may need refinement for real-world docs sites.
- If no API patterns are found, the app creates a fallback MCP tool so the pipeline still completes end-to-end.
