# Doc2MCP

Convert documentation websites into MCP (Model Context Protocol) servers.

## Features

- Scrape documentation websites using Playwright
- Parse and extract content using BeautifulSoup
- Extract API endpoints and functions from markdown
- Generate MCP server code automatically

## Installation

1. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Install Playwright browsers:
```bash
playwright install chromium
```

## Usage

1. Start the server:
```bash
cd backend
python main.py
```

2. Open your browser and navigate to:
```
http://localhost:8000
```

3. Enter a documentation URL and click "Generate MCP Server"

## Project Structure

```
Doc2MCP/
├── backend/
│   ├── main.py              # FastAPI application
│   ├── scraper/
│   │   └── crawler.py       # Playwright web scraper
│   ├── parser/
│   │   └── content_parser.py # HTML to Markdown parser
│   ├── extractor/
│   │   └── api_extractor.py  # API extraction logic
│   ├── mcp_generator/
│   │   └── server_generator.py # MCP server generator
│   └── utils/
│       └── url_utils.py     # URL utilities
├── frontend/
│   └── templates/
│       └── index.html       # Frontend UI
├── requirements.txt
└── README.md
```

## API Endpoints

### POST /process
Start processing a documentation website.

Request:
```json
{
  "url": "https://docs.example.com",
  "depth": 2,
  "max_pages": 20
}
```

Response:
```json
{
  "status": "processing",
  "pages_scraped": 0,
  "apis_extracted": 0,
  "download_links": {
    "json": "/download/{session_id}/json",
    "mcp_server": "/download/{session_id}/zip"
  }
}
```

### GET /status/{session_id}
Get the processing status of a session.

### GET /download/{session_id}/{file_type}
Download generated files (json or zip).

## Generated MCP Server

The generated MCP server includes tool functions for each API endpoint found in the documentation. Each function is decorated with `@mcp.tool()` and can be used directly with FastMCP.

Example:
```python
@mcp.tool()
def tool_create_user(name: str, email: str) -> dict:
    """Create a new user"""
    return {"status": "success", "params": {"name": name, "email": email}}
```

## License

MIT
