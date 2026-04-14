# Doc2MCP - Quick Start Guide

## Prerequisites

- Python 3.8 or higher
- Git (optional)
- Internet connection (for scraping)

## Installation Steps

### 1. Clone or Download

```bash
# If you have git
git clone <repository-url>
cd Doc2MCP

# Or just download and extract the files
```

### 2. Create Virtual Environment

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**macOS/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Install Playwright Browser

```bash
playwright install chromium
```

### 5. Run the Application

```bash
cd backend
python main.py
```

### 6. Open in Browser

Navigate to: **http://localhost:8000**

## Usage

1. **Enter Documentation URL**: Paste the URL of the documentation website you want to convert
2. **Configure Settings** (optional):
   - **Crawl Depth**: How deep to follow links (1-5, default: 2)
   - **Max Pages**: Maximum number of pages to scrape (1-100, default: 20)
3. **Click "Generate MCP Server"**: The system will:
   - Scrape the documentation
   - Parse the content
   - Extract API endpoints
   - Generate MCP server code
4. **Download Results**: Once complete, download:
   - **JSON file**: Structured API data
   - **ZIP file**: Complete MCP server code

## Example

Try with a public API documentation:

```
URL: https://jsonplaceholder.typicode.com/
Depth: 1
Max Pages: 5
```

## Troubleshooting

### Installation Issues

**Problem**: `playwright` installation fails
**Solution**: Make sure you have Chrome/Chromium installed on your system

**Problem**: Module not found errors
**Solution**: Ensure you're in the virtual environment and have installed all requirements

### Runtime Issues

**Problem**: "Browser not found" error
**Solution**: Run `playwright install chromium`

**Problem**: Scraping takes too long
**Solution**: Reduce `max_pages` and `depth` values

**Problem**: No APIs extracted
**Solution**: Try a different documentation site with clear API documentation

## API Structure

The generated JSON has this format:

```json
[
  {
    "name": "get_users",
    "endpoint": "/users",
    "method": "GET",
    "description": "Get all users",
    "parameters": {}
  },
  {
    "name": "create_user",
    "endpoint": "/users",
    "method": "POST",
    "description": "Create a new user",
    "parameters": {
      "name": "string",
      "email": "string"
    }
  }
]
```

## Generated MCP Server

The generated Python file includes:
- FastMCP server initialization
- Tool functions for each API endpoint
- Proper type hints
- Docstrings with descriptions
- Mock implementations (ready to be enhanced)

## Customization

### Modify Scraping Behavior

Edit `backend/scraper/crawler.py` to:
- Add custom headers
- Change wait times
- Implement rate limiting
- Add authentication support

### Enhance API Extraction

Edit `backend/extractor/api_extractor.py` to:
- Add more patterns
- Improve parameter detection
- Support more documentation formats

### Customize MCP Generation

Edit `backend/mcp_generator/server_generator.py` to:
- Change code style
- Add custom imports
- Implement actual API calls
- Add error handling

## Development

To extend the project:

1. **Add new endpoints**: Edit `backend/main.py`
2. **Improve UI**: Edit `frontend/templates/index.html`
3. **Add features**: Create new modules in `backend/`

## Support

For issues or questions:
1. Check the main README
2. Review the code comments
3. Test individual components with `test_setup.py`

Run tests:
```bash
python test_setup.py
```

## Next Steps

1. ✅ Complete installation
2. ✅ Start the server
3. ✅ Try it with sample documentation
4. ⬜ Download and review generated files
5. ⬜ Integrate MCP server into your project
6. ⬜ Customize for your needs

Enjoy using Doc2MCP!
