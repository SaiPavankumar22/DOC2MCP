# Documentation MCP Server

An MCP (Model Context Protocol) server that automatically scrapes documentation for any software from the internet and official websites.

## Features

- Accepts software name as input
- Automatically discovers official websites
- Finds and scrapes documentation pages
- Serves scraped documentation via MCP protocol
- Fallback HTTP server if MCP is not available
- Rate limiting to be respectful to websites
- Error handling for unreachable sites

## Installation

1. Clone or copy this repository to your local machine
2. Navigate to the `docs_server` directory
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

### As MCP Server (Recommended)

Run the MCP server directly:
```bash
python mcp_server.py
```

The server will communicate via stdin/stdout using the MCP protocol.

### As HTTP Server (Fallback)

If MCP dependencies are not available, the server will automatically fall back to HTTP mode:
```bash
python mcp_server.py
```
Then access the endpoints:
- `POST /scrape` - Scrape documentation for a software
- `POST /summary` - Get a summary of documentation
- `GET /health` - Health check

## API Endpoints (HTTP Mode)

### Scrape Documentation

**POST** `/scrape`

Request Body:
```json
{
  "software_name": "python",
  "max_pages": 10
}
```

Response:
```json
{
  "software_name": "python",
  "official_urls": ["https://www.python.org"],
  "documentation_pages": [
    {
      "url": "https://docs.python.org/3/tutorial/",
      "title": "Python Tutorial",
      "content": "...",
      "scraped_at": 1234567890.123
    }
  ],
  "total_pages_scraped": 5,
  "scraped_at": 1234567890.123
}
```

### Get Documentation Summary

**POST** `/summary`

Request Body:
```json
{
  "software_name": "python",
  "max_pages": 5
}
```

Response:
```json
{
  "software_name": "python",
  "official_urls": ["https://www.python.org"],
  "total_pages_found": 5,
  "documentation_titles": [
    "Python Tutorial",
    "Python Library Reference",
    "Python Language Reference"
  ],
  "scraped_at": 1234567890.123
}
```

## How It Works

1. **Software Name Input**: User provides the name of software they want documentation for
2. **Official Website Discovery**: The server tries common patterns to find the official website
3. **Documentation Link Discovery**: Finds links likely to contain documentation (paths like /docs/, /documentation/, etc.)
4. **Content Scraping**: Scrapes text content from discovered documentation pages
5. **Result Formatting**: Returns structured JSON with scraped content

## Limitations

- Relies on heuristic patterns to find documentation
- May not work for websites with aggressive anti-bot measures
- Limited to publicly accessible documentation
- Respects robots.txt implicitly through rate limiting
- Some JavaScript-heavy sites may not scrape correctly

## Example Usage

```python
# Using the scraper directly
from doc_scraper import scrape_software_docs

result = scrape_software_docs("react")
print(json.dumps(result, indent=2))
```

## Requirements

- Python 3.7+
- requests
- beautifulsoup4
- lxml
- mcp (for MCP mode)

## License

MIT