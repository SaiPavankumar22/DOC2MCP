# Doc2MCP Usage Examples

This guide provides practical examples of using Doc2MCP with different types of documentation.

## Example 1: Simple REST API Documentation

### Input
- **URL**: `https://jsonplaceholder.typicode.com/`
- **Depth**: 1
- **Max Pages**: 5

### Expected Output
```json
[
  {
    "name": "get_posts",
    "endpoint": "/posts",
    "method": "GET",
    "description": "Get all posts",
    "parameters": {}
  },
  {
    "name": "get_post",
    "endpoint": "/posts/1",
    "method": "GET",
    "description": "Get a single post",
    "parameters": {}
  },
  {
    "name": "create_post",
    "endpoint": "/posts",
    "method": "POST",
    "description": "Create a new post",
    "parameters": {
      "title": "string",
      "body": "string",
      "userId": "integer"
    }
  },
  {
    "name": "update_post",
    "endpoint": "/posts/1",
    "method": "PUT",
    "description": "Update a post",
    "parameters": {}
  },
  {
    "name": "delete_post",
    "endpoint": "/posts/1",
    "method": "DELETE",
    "description": "Delete a post",
    "parameters": {}
  }
]
```

### Generated MCP Server

```python
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("JSONPlaceholder_Server")

@mcp.tool()
def tool_get_posts(**kwargs: Any) -> dict:
    """Get all posts"""
    return {"status": "success"}

@mcp.tool()
def tool_create_post(title: str, body: str, userId: int) -> dict:
    """Create a new post"""
    return {
        "status": "success",
        "params": {"title": title, "body": body, "userId": userId}
    }
```

## Example 2: GitHub API Documentation

### Input
- **URL**: `https://docs.github.com/en/rest`
- **Depth**: 2
- **Max Pages**: 10

### What Gets Extracted

- Repositories API endpoints
- Users API endpoints
- Issues API endpoints
- Pull requests API endpoints
- Actions API endpoints
- And many more...

### Example Extracted APIs

```json
[
  {
    "name": "list_repositories_for_user",
    "endpoint": "/users/{username}/repos",
    "method": "GET",
    "description": "List public repositories for a user",
    "parameters": {
      "username": "string",
      "type": "string",
      "sort": "string",
      "direction": "string"
    }
  },
  {
    "name": "create_repository",
    "endpoint": "/user/repos",
    "method": "POST",
    "description": "Create a new repository",
    "parameters": {
      "name": "string",
      "description": "string",
      "private": "boolean"
    }
  }
]
```

## Example 3: OpenWeatherMap API

### Input
- **URL**: `https://openweathermap.org/api`
- **Depth**: 1
- **Max Pages**: 5

### Extracted Endpoints

```json
[
  {
    "name": "get_current_weather",
    "endpoint": "/data/2.5/weather",
    "method": "GET",
    "description": "Get current weather data",
    "parameters": {
      "q": "string",
      "appid": "string",
      "units": "string"
    }
  },
  {
    "name": "get_forecast",
    "endpoint": "/data/2.5/forecast",
    "method": "GET",
    "description": "Get weather forecast",
    "parameters": {
      "q": "string",
      "appid": "string",
      "cnt": "integer"
    }
  }
]
```

## Example 4: Stripe API Documentation

### Input
- **URL**: `https://stripe.com/docs/api`
- **Depth**: 2
- **Max Pages**: 15

### Extracted APIs

```json
[
  {
    "name": "create_customer",
    "endpoint": "/v1/customers",
    "method": "POST",
    "description": "Create a customer",
    "parameters": {
      "email": "string",
      "name": "string",
      "metadata": "object"
    }
  },
  {
    "name": "retrieve_customer",
    "endpoint": "/v1/customers/{id}",
    "method": "GET",
    "description": "Retrieve a customer",
    "parameters": {
      "id": "string"
    }
  },
  {
    "name": "create_charge",
    "endpoint": "/v1/charges",
    "method": "POST",
    "description": "Create a charge",
    "parameters": {
      "amount": "integer",
      "currency": "string",
      "customer": "string"
    }
  }
]
```

## Example 5: E-commerce API

### Input
- **URL**: `https://fakestoreapi.com/docs`
- **Depth**: 1
- **Max Pages**: 5

### Results

```json
[
  {
    "name": "get_all_products",
    "endpoint": "/products",
    "method": "GET",
    "description": "Get all products",
    "parameters": {}
  },
  {
    "name": "get_product_by_id",
    "endpoint": "/products/{id}",
    "method": "GET",
    "description": "Get product by ID",
    "parameters": {
      "id": "integer"
    }
  },
  {
    "name": "get_products_in_category",
    "endpoint": "/products/category/{category}",
    "method": "GET",
    "description": "Get products in category",
    "parameters": {
      "category": "string"
    }
  },
  {
    "name": "create_product",
    "endpoint": "/products",
    "method": "POST",
    "description": "Create a new product",
    "parameters": {
      "title": "string",
      "price": "number",
      "description": "string",
      "image": "string",
      "category": "string"
    }
  }
]
```

## Example 6: Internal Company API

### Scenario
You have internal API documentation at `https://api.internal.company.com/docs`

### Step-by-Step Process

1. **Enter URL**: `https://api.internal.company.com/docs`
2. **Set depth**: 2
3. **Set max pages**: 20
4. **Click "Generate MCP Server"**

### Processing Flow

```
[1] Scraping: api.internal.company.com/docs (1/20)
    - Found 15 internal links
[2] Scraping: api.internal.company.com/docs/authentication (2/20)
    - Found 3 internal links
[3] Scraping: api.internal.company.com/docs/users (3/20)
    - Found 5 internal links
...
[15] Scraping complete
[16] Parsing content...
[17] Extracting APIs...
[18] Generating MCP server...
[19] Done!
```

### Generated Output

```json
{
  "pages_scraped": 15,
  "apis_extracted": 23,
  "download_links": {
    "json": "/download/abc123/json",
    "mcp_server": "/download/abc123/zip"
  }
}
```

## Example 7: SDK Documentation

### Input
- **URL**: `https://docs.example.com/sdk/python`
- **Depth**: 2
- **Max Pages**: 10

### What Gets Extracted

```json
[
  {
    "name": "client_init",
    "endpoint": "function:Client",
    "method": "FUNCTION",
    "description": "Initialize the client",
    "parameters": {
      "api_key": "string",
      "timeout": "integer",
      "max_retries": "integer"
    }
  },
  {
    "name": "create_instance",
    "endpoint": "function:client.create",
    "method": "FUNCTION",
    "description": "Create a new instance",
    "parameters": {
      "name": "string",
      "config": "object"
    }
  }
]
```

## Example 8: GraphQL API Documentation

### Input
- **URL**: `https://graphql.org/learn/queries/`
- **Depth**: 1
- **Max Pages**: 5

### Extracted Patterns

```json
[
  {
    "name": "query_users",
    "endpoint": "query",
    "method": "GRAPHQL",
    "description": "Query users",
    "parameters": {
      "id": "ID",
      "name": "String"
    }
  },
  {
    "name": "mutation_create_user",
    "endpoint": "mutation",
    "method": "GRAPHQL",
    "description": "Create a user",
    "parameters": {
      "input": "CreateUserInput"
    }
  }
]
```

## Example 9: Multi-Page Documentation

### Input
- **URL**: `https://docs.djangoproject.com/en/4.2/`
- **Depth**: 3
- **Max Pages**: 25

### Coverage

This will crawl:
- Main documentation page
- Tutorial sections
- Topics
- Reference
- How-to guides
- And more...

### Results

```json
{
  "pages_scraped": 25,
  "apis_extracted": 150,
  "endpoints_covered": [
    "/topics/db/queries",
    "/topics/auth/default",
    "/topics/forms/modelforms",
    "/ref/class-based-views",
    "/ref/request-response"
  ]
}
```

## Example 10: Documentation with Code Examples

### Input
- **URL**: `https://docs.example.com/api-guide`
- **Depth**: 1
- **Max Pages**: 5

### What Gets Captured

1. API endpoints
2. Code examples in multiple languages
3. Parameter descriptions
4. Response formats
5. Authentication methods
6. Error codes

### Example with Code

```json
{
  "name": "create_resource",
  "endpoint": "/resources",
  "method": "POST",
  "description": "Create a new resource",
  "parameters": {
    "name": "string",
    "type": "string"
  },
  "example_request": {
    "method": "POST",
    "url": "/resources",
    "body": {
      "name": "Example",
      "type": "demo"
    }
  },
  "example_response": {
    "status": 201,
    "body": {
      "id": 123,
      "name": "Example",
      "type": "demo"
    }
  }
}
```

## Best Practices

### 1. Start Small
```python
# Good for testing
url = "https://jsonplaceholder.typicode.com/"
depth = 1
max_pages = 5
```

### 2. Increase Gradually
```python
# After testing
url = "https://api.github.com/docs"
depth = 2
max_pages = 20
```

### 3. Review Before Use
```python
# Always review generated code
with open("mcp_server.py") as f:
    code = f.read()
    # Check for issues
    # Add authentication
    # Implement actual calls
```

### 4. Customize Output
```python
# Modify server_generator.py for custom output
class CustomMCPGenerator(MCPGenerator):
    def generate_function_signature(self, api):
        # Add your custom logic
        pass
```

## Common Patterns

### Pattern 1: REST API
```json
{
  "method": "GET|POST|PUT|DELETE",
  "endpoint": "/resources/{id}",
  "parameters": {
    "id": "string",
    "query": "string"
  }
}
```

### Pattern 2: Function/SDK
```json
{
  "method": "FUNCTION",
  "endpoint": "function:name",
  "parameters": {
    "arg1": "type",
    "arg2": "type"
  }
}
```

### Pattern 3: GraphQL
```json
{
  "method": "QUERY|MUTATION",
  "endpoint": "graphql",
  "parameters": {
    "query": "string",
    "variables": "object"
  }
}
```

## Error Handling

### Invalid URL
```json
{
  "error": "Invalid URL. Must start with http:// or https://"
}
```

### Timeout
```json
{
  "error": "Request timeout. Try reducing max_pages or depth."
}
```

### No APIs Found
```json
{
  "warning": "No APIs found. Try a different documentation source."
}
```

## Performance Tips

### 1. Limit Scope
```python
# Don't crawl everything
depth = 2  # Not 5
max_pages = 20  # Not 100
```

### 2. Use Specific URLs
```python
# Instead of
url = "https://docs.example.com/"  # Crawls everything

# Use
url = "https://docs.example.com/api/reference"  # Specific section
```

### 3. Filter Results
```python
# In api_extractor.py
def should_include(self, api):
    # Custom filtering logic
    return api['method'] in ['GET', 'POST']
```

## Advanced Usage

### Custom Extraction
```python
# Extend APIExtractor
class MyExtractor(APIExtractor):
    def extract_graphql(self, text):
        # Custom GraphQL extraction
        pass
    
    def extract_grpc(self, text):
        # Custom gRPC extraction
        pass
```

### Custom Generation
```python
# Extend MCPGenerator
class MyGenerator(MCPGenerator):
    def generate_with_auth(self, api, auth_type):
        # Add authentication
        pass
    
    def generate_with_validation(self, api):
        # Add input validation
        pass
```

### Custom Scraping
```python
# Extend DocumentationScraper
class AuthenticatedScraper(DocumentationScraper):
    async def login(self, username, password):
        # Handle authentication
        pass
```

## Integration Examples

### With Claude Desktop
```python
# Generated mcp_server.py
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("My_API")

@mcp.tool()
def get_users() -> dict:
    """Get all users from the API"""
    # Implementation
    pass

# Run with Claude Desktop
if __name__ == "__main__":
    mcp.run()
```

### With Custom Frontend
```javascript
// Call Doc2MCP API
const response = await fetch('/process', {
  method: 'POST',
  headers: {'Content-Type': 'application/json'},
  body: JSON.stringify({
    url: 'https://api.example.com/docs',
    depth: 2,
    max_pages: 20
  })
});

const data = await response.json();
// Use download links
```

### With CI/CD
```yaml
# GitHub Actions
- name: Generate MCP Server
  run: |
    curl -X POST http://localhost:8000/process \
      -H "Content-Type: application/json" \
      -d '{"url": "https://api.example.com/docs"}'
    
    # Download and commit
    wget http://localhost:8000/download/{session}/zip
```

## Testing Generated Code

### 1. Run the Server
```bash
cd output/{session_id}
python mcp_server.py
```

### 2. Test a Tool
```python
from mcp_server import tool_get_users

result = tool_get_users()
print(result)
```

### 3. Integrate
```python
# Add to your Claude config
{
  "mcpServers": {
    "my_api": {
      "command": "python",
      "args": ["/path/to/mcp_server.py"]
    }
  }
}
```

## Troubleshooting

### Issue: No APIs Extracted
**Solution**: Try documentation with clearer API structure

### Issue: Incomplete Parameters
**Solution**: Manually review and add parameters

### Issue: Wrong Types
**Solution**: Edit generated code to fix types

### Issue: Missing Authentication
**Solution**: Add authentication to generated code

## Summary

Doc2MCP can handle various types of documentation:
- ✅ REST APIs
- ✅ GraphQL APIs
- ✅ SDKs
- ✅ Multi-page docs
- ✅ Code examples
- ✅ JSON/YAML specs

Tips for best results:
1. Start with well-structured documentation
2. Use appropriate depth and page limits
3. Review generated code
4. Customize as needed
5. Test thoroughly

For more examples, see the main documentation or try it yourself!
