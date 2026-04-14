# Doc2MCP Configuration

This file contains customizable settings for the Doc2MCP application.

## Application Settings

```python
# backend/config.py
```

Create this file to customize behavior:

```python
# Application Configuration
APP_CONFIG = {
    # Server settings
    "host": "0.0.0.0",
    "port": 8000,
    "debug": False,
    
    # Scraping settings
    "default_depth": 2,
    "default_max_pages": 20,
    "request_timeout": 30,  # seconds
    "wait_after_load": 1,   # seconds
    
    # Rate limiting
    "delay_between_requests": 0.5,  # seconds
    "max_retries": 3,
    
    # Content parsing
    "chunk_size": 800,  # words per chunk
    "preserve_code_blocks": True,
    
    # Output
    "output_directory": "output",
    "keep_files_for_days": 7,
    
    # Logging
    "log_level": "INFO",
    "log_file": "doc2mcp.log"
}
```

## Customization Examples

### 1. Change Default Settings

Edit `backend/main.py`:

```python
class ProcessRequest(BaseModel):
    url: str
    depth: int = 3  # Change default
    max_pages: int = 50  # Change default
```

### 2. Add Custom Headers

Edit `backend/scraper/crawler.py`:

```python
context = await self.browser.new_context(
    user_agent='Your Custom User Agent',
    extra_http_headers={
        'Accept-Language': 'en-US,en;q=0.9',
        'Accept': 'text/html,application/json',
    }
)
```

### 3. Modify Content Extraction

Edit `backend/parser/content_parser.py`:

```python
# Add more unwanted tags
self.unwanted_tags = [
    'script', 'style', 'nav', 'footer', 
    'header', 'sidebar', 'aside', 'noscript',
    'iframe', 'form', 'button', 'input',
    'advertisement', 'banner', 'popup'  # Add custom
]

# Add more unwanted classes
self.unwanted_classes = [
    'nav', 'navigation', 'menu', 'sidebar', 
    'footer', 'header', 'breadcrumb', 'toc',
    'social', 'share', 'comments', 'ads'  # Add custom
]
```

### 4. Enhance API Extraction

Edit `backend/extractor/api_extractor.py`:

```python
# Add more HTTP methods
self.http_methods = [
    'GET', 'POST', 'PUT', 'DELETE', 'PATCH',
    'HEAD', 'OPTIONS', 'TRACE', 'CONNECT'  # Add more
]

# Add custom patterns
self.custom_patterns = [
    r'\[DELETE\]\([^)]+\)',  # Markdown-style links
    r'`[^`]+`/[^`]+`',         # Inline code style
]
```

### 5. Customize MCP Generation

Edit `backend/mcp_generator/server_generator.py`:

```python
# Add custom imports
self.imports = [
    "from mcp.server.fastmcp import FastMCP",
    "import httpx",
    "from typing import Any, Dict, List, Optional",
    "import asyncio",
    # Add your custom imports here
]

# Add authentication support
def generate_with_auth(self, api, auth_type='bearer'):
    # Generate code with authentication
    pass
```

### 6. UI Customization

Edit `frontend/templates/index.html`:

```html
<!-- Change color scheme -->
<style>
    body {
        background: linear-gradient(135deg, #YOUR_COLOR 0%, #YOUR_COLOR2 100%);
    }
    .btn-generate {
        background: linear-gradient(135deg, #YOUR_COLOR 0%, #YOUR_COLOR2 100%);
    }
</style>
```

## Environment Variables

Create a `.env` file:

```bash
# .env
DOC2MCP_HOST=0.0.0.0
DOC2MCP_PORT=8000
DOC2MCP_DEBUG=false
DOC2MCP_MAX_PAGES=50
DOC2MCP_DEFAULT_DEPTH=3
DOC2MCP_LOG_LEVEL=INFO
```

Load in `backend/main.py`:

```python
from dotenv import load_dotenv
import os

load_dotenv()

DEBUG = os.getenv('DOC2MCP_DEBUG', 'false').lower() == 'true'
HOST = os.getenv('DOC2MCP_HOST', '0.0.0.0')
PORT = int(os.getenv('DOC2MCP_PORT', '8000'))
```

## Advanced Features

### 1. Add Authentication

```python
# backend/scraper/authenticated_crawler.py
async def scrape_with_auth(self, url, username, password):
    context = await self.browser.new_context()
    await context.authenticate(username, password)
    # ... rest of scraping logic
```

### 2. Add Caching

```python
# backend/utils/cache.py
import hashlib
from functools import lru_cache

def cache_key(url, depth, max_pages):
    return hashlib.md5(f"{url}-{depth}-{max_pages}".encode()).hexdigest()

@lru_cache(maxsize=100)
def get_cached_result(cache_key):
    # Return cached result
    pass
```

### 3. Add Rate Limiting

```python
# backend/utils/rate_limiter.py
import asyncio
from collections import deque
import time

class RateLimiter:
    def __init__(self, max_calls, period):
        self.max_calls = max_calls
        self.period = period
        self.calls = deque()
    
    async def acquire(self):
        now = time.time()
        while self.calls and self.calls[0] < now - self.period:
            self.calls.popleft()
        
        if len(self.calls) >= self.max_calls:
            sleep_time = self.calls[0] + self.period - now
            await asyncio.sleep(sleep_time)
        
        self.calls.append(time.time())
```

### 4. Add Database Storage

```python
# backend/database/models.py
from sqlalchemy import Column, Integer, String, DateTime, JSON
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class ScrapeJob(Base):
    __tablename__ = 'scrape_jobs'
    
    id = Column(Integer, primary_key=True)
    url = Column(String)
    status = Column(String)
    created_at = Column(DateTime)
    completed_at = Column(DateTime)
    results = Column(JSON)
```

## Performance Tuning

### 1. Increase Concurrency

```python
# backend/scraper/crawler.py
async def crawl(self, start_url):
    # Process multiple pages concurrently
    tasks = []
    for url_batch in self._batch_urls(to_visit, batch_size=5):
        tasks.append(self.scrape_batch(url_batch))
    
    results = await asyncio.gather(*tasks)
```

### 2. Optimize Memory Usage

```python
# Process pages incrementally
for url, html in pages.items():
    parsed = parser.parse(html)
    apis.extend(extractor.extract(parsed))
    # Don't store parsed pages, just extract and discard
```

### 3. Add Compression

```python
# backend/main.py
from fastapi import FastAPI
from fastapi.middleware.gzip import GZipMiddleware

app = FastAPI()
app.add_middleware(GZipMiddleware, minimum_size=1000)
```

## Monitoring

### Add Metrics

```python
# backend/utils/metrics.py
from prometheus_client import Counter, Histogram, generate_latest

scrape_counter = Counter('scrape_total', 'Total scrapes')
scrape_duration = Histogram('scrape_duration_seconds', 'Scrape duration')

@app.get("/metrics")
def metrics():
    return Response(content=generate_latest(), media_type="text/plain")
```

## Security

### 1. Add Input Validation

```python
# backend/main.py
from pydantic import validator

class ProcessRequest(BaseModel):
    url: str
    depth: int = 2
    
    @validator('url')
    def validate_url(cls, v):
        if not v.startswith(('http://', 'https://')):
            raise ValueError('URL must start with http:// or https://')
        return v
    
    @validator('depth')
    def validate_depth(cls, v):
        if v < 1 or v > 10:
            raise ValueError('Depth must be between 1 and 10')
        return v
```

### 2. Add Rate Limiting

```python
# backend/main.py
from fastapi import Request
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@app.post("/process")
@limiter.limit("5/minute")
async def process(request: ProcessRequest, request: Request):
    # ...
```

## Deployment

### Docker

```dockerfile
# Dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN playwright install chromium

EXPOSE 8000

CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Docker Compose

```yaml
# docker-compose.yml
version: '3.8'

services:
  doc2mcp:
    build: .
    ports:
      - "8000:8000"
    volumes:
      - ./output:/app/output
    environment:
      - DEBUG=false
```

## Troubleshooting

### Common Issues

1. **Browser not launching**: Run `playwright install chromium`
2. **Timeout errors**: Increase `request_timeout` in config
3. **Memory issues**: Reduce `max_pages` or process incrementally
4. **No APIs extracted**: Check if documentation has clear API patterns
5. **Slow performance**: Enable concurrency or reduce scope

## Support

For more customization options:
- Check `backend/` for all modules
- Review `frontend/templates/index.html` for UI changes
- See `README.md` for basic usage
- Check `QUICKSTART.md` for getting started

## Contributing

To extend Doc2MCP:

1. Fork the repository
2. Create a feature branch
3. Add your customization
4. Test thoroughly
5. Submit a pull request

## License

MIT License - See LICENSE file for details
