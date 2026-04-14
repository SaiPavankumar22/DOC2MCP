"""
MCP Server for Automatic Documentation Scraping
This server provides tools to scrape documentation for any software and serve it via MCP.
"""

import asyncio
import json
import logging
from typing import Any, Dict, List, Optional
from doc_scraper import scrape_software_docs, get_documentation_summary, DocumentationScraper

# Try to import MCP - if not available, we'll create a simple HTTP server fallback
try:
    from mcp.server.models import InitializationOptions
    import mcp.server.stdio
    import mcp.types as types
    from mcp.server import NotificationOptions, Server
    MCP_AVAILABLE = True
except ImportError:
    MCP_AVAILABLE = False
    logger.warning("MCP not available, falling back to simple HTTP server")

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

if MCP_AVAILABLE:
    # Create MCP server
    server = Server("documentation-scraper")

    @server.list_tools()
    async def handle_list_tools() -> list[types.Tool]:
        """List available tools."""
        return [
            types.Tool(
                name="scrape_software_documentation",
                description="Scrape documentation for any software from the internet and official websites",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "software_name": {
                            "type": "string",
                            "description": "Name of the software to scrape documentation for"
                        },
                        "max_pages": {
                            "type": "integer",
                            "description": "Maximum number of documentation pages to scrape (default: 10)",
                            "default": 10
                        }
                    },
                    "required": ["software_name"]
                }
            ),
            types.Tool(
                name="get_documentation_summary",
                description="Get a summary of scraped documentation for a software",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "software_name": {
                            "type": "string",
                            "description": "Name of the software to get documentation summary for"
                        },
                        "max_pages": {
                            "type": "integer",
                            "description": "Maximum number of documentation pages to check (default: 5)",
                            "default": 5
                        }
                    },
                    "required": ["software_name"]
                }
            )
        ]

    @server.call_tool()
    async def handle_call_tool(name: str, arguments: dict) -> list[types.TextContent | types.ImageContent | types.EmbeddedResource]:
        """Handle tool calls."""
        if name == "scrape_software_documentation":
            software_name = arguments.get("software_name", "")
            max_pages = arguments.get("max_pages", 10)
            
            if not software_name:
                return [types.TextContent(
                    type="text",
                    text="Error: software_name is required"
                )]
            
            try:
                # Use our scraper
                scraper = DocumentationScraper()
                result = scraper.scrape_software_documentation(software_name, max_pages)
                return [types.TextContent(
                    type="text",
                    text=json.dumps(result, indent=2, ensure_ascii=False)
                )]
            except Exception as e:
                logger.error(f"Error scraping documentation: {e}")
                return [types.TextContent(
                    type="text",
                    text=json.dumps({
                        "error": f"Failed to scrape documentation: {str(e)}",
                        "software_name": software_name
                    }, indent=2)
                )]

        elif name == "get_documentation_summary":
            software_name = arguments.get("software_name", "")
            max_pages = arguments.get("max_pages", 5)
            
            if not software_name:
                return [types.TextContent(
                    type="text",
                    text="Error: software_name is required"
                )]
            
            try:
                scraper = DocumentationScraper()
                result = scraper.scrape_software_documentation(software_name, max_pages)
                
                # Create summary
                summary = {
                    "software_name": result["software_name"],
                    "official_urls": result["official_urls"],
                    "total_pages_found": result["total_pages_scraped"],
                    "documentation_titles": [page.get("title", "Untitled") for page in result["documentation_pages"][:5]],
                    "scraped_at": result["scraped_at"]
                }
                return [types.TextContent(
                    type="text",
                    text=json.dumps(summary, indent=2, ensure_ascii=False)
                )]
            except Exception as e:
                logger.error(f"Error getting documentation summary: {e}")
                return [types.TextContent(
                    type="text",
                    text=json.dumps({
                        "error": f"Failed to get documentation summary: {str(e)}",
                        "software_name": software_name
                    }, indent=2)
                )]

        else:
            return [types.TextContent(
                type="text",
                text=f"Error: Unknown tool '{name}'"
            )]

    async def main():
        """Run the MCP server."""
        # Import here to avoid issues with event loops
        import mcp.server.stdio
        
        async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
            await server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name="documentation-scraper",
                    server_version="1.0.0",
                    capabilities=server.get_capabilities(
                        notification_options=NotificationOptions(),
                        experimental_capabilities={},
                    ),
                ),
            )

else:
    # Fallback HTTP server using Flask
    from flask import Flask, request, jsonify
    
    app = Flask(__name__)
    scraper = DocumentationScraper()

    @app.route('/scrape', methods=['POST'])
    def scrape_documentation():
        """HTTP endpoint to scrape documentation"""
        data = request.get_json()
        if not data or 'software_name' not in data:
            return jsonify({"error": "software_name is required"}), 400
        
        software_name = data['software_name']
        max_pages = data.get('max_pages', 10)
        
        try:
            result = scraper.scrape_software_documentation(software_name, max_pages)
            return jsonify(result)
        except Exception as e:
            logger.error(f"Error scraping documentation: {e}")
            return jsonify({
                "error": f"Failed to scrape documentation: {str(e)}",
                "software_name": software_name
            }), 500

    @app.route('/summary', methods=['POST'])
    def documentation_summary():
        """HTTP endpoint to get documentation summary"""
        data = request.get_json()
        if not data or 'software_name' not in data:
            return jsonify({"error": "software_name is required"}), 400
        
        software_name = data['software_name']
        max_pages = data.get('max_pages', 5)
        
        try:
            result = scraper.scrape_software_documentation(software_name, max_pages)
            
            # Create summary
            summary = {
                "software_name": result["software_name"],
                "official_urls": result["official_urls"],
                "total_pages_found": result["total_pages_scraped"],
                "documentation_titles": [page.get("title", "Untitled") for page in result["documentation_pages"][:5]],
                "scraped_at": result["scraped_at"]
            }
            return jsonify(summary)
        except Exception as e:
            logger.error(f"Error getting documentation summary: {e}")
            return jsonify({
                "error": f"Failed to get documentation summary: {str(e)}",
                "software_name": software_name
            }), 500

    @app.route('/health', methods=['GET'])
    def health_check():
        """Health check endpoint"""
        return jsonify({"status": "healthy", "service": "documentation-scraper"})

    def run_http_server():
        """Run the HTTP server"""
        logger.info("Starting HTTP server on http://localhost:8000")
        app.run(host='0.0.0.0', port=8000, debug=False)

if __name__ == "__main__":
    if MCP_AVAILABLE:
        logger.info("Starting MCP server...")
        asyncio.run(main())
    else:
        logger.info("Starting HTTP fallback server...")
        run_http_server()