"""
Simple HTTP server to serve the HTML interface and provide API endpoints
for the documentation scraper. This runs alongside the MCP server.
"""

from flask import Flask, request, jsonify, send_from_directory
from doc_scraper import DocumentationScraper
import logging
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__, static_folder='.')
scraper = DocumentationScraper()

@app.route('/')
def index():
    """Serve the main HTML interface"""
    return send_from_directory('.', 'index.html')

@app.route('/<path:path>')
def static_files(path):
    """Serve static files (CSS, JS, etc.)"""
    return send_from_directory('.', path)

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
    return jsonify({"status": "healthy", "service": "documentation-scraper-http"})

if __name__ == "__main__":
    port = int(os.environ.get('PORT', 8000))
    logger.info(f"Starting HTTP server on http://localhost:{port}")
    app.run(host='0.0.0.0', port=port, debug=False)