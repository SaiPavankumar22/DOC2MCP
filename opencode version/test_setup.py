#!/usr/bin/env python3
"""
Test script for Doc2MCP
"""

import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), "backend"))


def test_imports():
    print("Testing imports...")

    try:
        from utils.url_utils import is_valid_url, get_domain

        print("✓ utils.url_utils")
    except ImportError as e:
        print(f"✗ utils.url_utils: {e}")
        return False

    try:
        from parser.content_parser import ContentParser

        print("✓ parser.content_parser")
    except ImportError as e:
        print(f"✗ parser.content_parser: {e}")
        return False

    try:
        from extractor.api_extractor import APIExtractor

        print("✓ extractor.api_extractor")
    except ImportError as e:
        print(f"✗ extractor.api_extractor: {e}")
        return False

    try:
        from mcp_generator.server_generator import MCPGenerator

        print("✓ mcp_generator.server_generator")
    except ImportError as e:
        print(f"✗ mcp_generator.server_generator: {e}")
        return False

    return True


def test_url_utils():
    print("\nTesting URL utilities...")

    from utils.url_utils import is_valid_url, get_domain

    test_urls = [
        ("https://example.com/docs", True),
        ("http://api.example.com", True),
        ("invalid-url", False),
        ("ftp://files.com", False),
    ]

    for url, expected in test_urls:
        result = is_valid_url(url)
        status = "✓" if result == expected else "✗"
        print(f"{status} is_valid_url('{url}') = {result}")

    domain = get_domain("https://api.example.com/docs/page")
    print(f"✓ get_domain('https://api.example.com/docs/page') = {domain}")


def test_parser():
    print("\nTesting content parser...")

    from parser.content_parser import ContentParser

    parser = ContentParser()

    test_html = """
    <html>
    <body>
        <nav>Navigation</nav>
        <main>
            <h1>API Documentation</h1>
            <p>This is the main content.</p>
            <pre><code>curl -X GET /api/users</code></pre>
        </main>
        <footer>Footer</footer>
    </body>
    </html>
    """

    cleaned = parser.clean_html(test_html)
    print(f"✓ HTML cleaned successfully ({len(cleaned)} chars)")

    markdown = parser.html_to_markdown(test_html)
    print(f"✓ HTML to Markdown conversion ({len(markdown)} chars)")


def test_extractor():
    print("\nTesting API extractor...")

    from extractor.api_extractor import APIExtractor

    extractor = APIExtractor()

    test_markdown = """
    # User API
    
    ## GET /api/users
    Get all users
    
    ## POST /api/users
    Create a new user
    
    ```json
    {
      "name": "John",
      "email": "john@example.com"
    }
    ```
    """

    apis = extractor.extract(test_markdown)
    print(f"✓ Extracted {len(apis)} APIs")

    for api in apis:
        print(f"  - {api['method']} {api['endpoint']}: {api['name']}")


def test_mcp_generator():
    print("\nTesting MCP generator...")

    from mcp_generator.server_generator import MCPGenerator

    generator = MCPGenerator()

    test_api = {
        "name": "create_user",
        "endpoint": "/api/users",
        "method": "POST",
        "description": "Create a new user",
        "parameters": {"name": "string", "email": "string"},
    }

    func_code = generator.generate_tool_function(test_api)
    print(f"✓ Generated function code ({len(func_code)} chars)")

    server_code = generator.generate_server([test_api], "TestServer")
    print(f"✓ Generated server code ({len(server_code)} chars)")


def main():
    print("=" * 50)
    print("Doc2MCP Test Suite")
    print("=" * 50)

    if not test_imports():
        print("\n✗ Import tests failed!")
        return 1

    test_url_utils()
    test_parser()
    test_extractor()
    test_mcp_generator()

    print("\n" + "=" * 50)
    print("All tests completed!")
    print("=" * 50)

    return 0


if __name__ == "__main__":
    sys.exit(main())
