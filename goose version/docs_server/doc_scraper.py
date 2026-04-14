import requests
from bs4 import BeautifulSoup
import re
import json
import time
from urllib.parse import urljoin, urlparse
from typing import Dict, List, Optional
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DocumentationScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        self.scraped_docs = {}
    
    def search_official_website(self, software_name: str) -> List[str]:
        """Search for official website of the software"""
        # Common patterns for official websites
        common_domains = [
            f"https://{software_name.lower()}.org",
            f"https://{software_name.lower()}.com",
            f"https://www.{software_name.lower()}.org",
            f"https://www.{software_name.lower()}.com",
            f"https://{software_name.lower()}.io",
            f"https://www.{software_name.lower()}.io"
        ]
        
        # Also try searching via Google (simplified - in real scenario you'd use search API)
        # For now, we'll just try common domains
        official_urls = []
        for url in common_domains:
            try:
                response = self.session.get(url, timeout=5)
                if response.status_code == 200:
                    official_urls.append(url)
                    logger.info(f"Found potential official site: {url}")
            except Exception as e:
                logger.debug(f"Failed to access {url}: {e}")
                continue
        
        return official_urls
    
    def find_documentation_links(self, base_url: str) -> List[str]:
        """Find documentation links on a given website"""
        doc_links = []
        try:
            response = self.session.get(base_url, timeout=10)
            if response.status_code != 200:
                return doc_links
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Look for common documentation link patterns
            doc_indicators = [
                'doc', 'documentation', 'docs', 'guide', 'tutorial', 
                'manual', 'help', 'support', 'api', 'reference'
            ]
            
            # Find all links
            links = soup.find_all('a', href=True)
            for link in links:
                href = link.get('href').lower()
                text = link.get_text().lower()
                
                # Check if link text or href indicates documentation
                if any(indicator in href or indicator in text for indicator in doc_indicators):
                    full_url = urljoin(base_url, link.get('href'))
                    if self.is_valid_url(full_url):
                        doc_links.append(full_url)
            
            # Also look for common documentation paths
            common_doc_paths = [
                '/docs/', '/documentation/', '/doc/', '/guides/', 
                '/tutorial/', '/help/', '/support/', '/api/', '/reference/'
            ]
            
            base_parsed = urlparse(base_url)
            base_domain = f"{base_parsed.scheme}://{base_parsed.netloc}"
            
            for path in common_doc_paths:
                doc_url = urljoin(base_domain, path)
                try:
                    resp = self.session.head(doc_url, timeout=5)
                    if resp.status_code == 200:
                        doc_links.append(doc_url)
                except:
                    pass
                    
        except Exception as e:
            logger.error(f"Error finding documentation links for {base_url}: {e}")
        
        return list(set(doc_links))  # Remove duplicates
    
    def is_valid_url(self, url: str) -> bool:
        """Check if URL is valid and accessible"""
        try:
            parsed = urlparse(url)
            return bool(parsed.netloc) and bool(parsed.scheme)
        except:
            return False
    
    def scrape_documentation_page(self, url: str) -> Dict:
        """Scrape content from a single documentation page"""
        try:
            response = self.session.get(url, timeout=15)
            if response.status_code != 200:
                return {"url": url, "error": f"HTTP {response.status_code}", "content": ""}
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style"]):
                script.decompose()
            
            # Get text content
            text = soup.get_text()
            
            # Clean up text
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text = ' '.join(chunk for chunk in chunks if chunk)
            
            # Limit content size
            if len(text) > 50000:  # Limit to ~50k characters
                text = text[:50000] + "... [content truncated]"
            
            # Extract title
            title_tag = soup.find('title')
            title = title_tag.get_text().strip() if title_tag else "No title"
            
            return {
                "url": url,
                "title": title,
                "content": text,
                "scraped_at": time.time()
            }
            
        except Exception as e:
            logger.error(f"Error scraping {url}: {e}")
            return {"url": url, "error": str(e), "content": ""}
    
    def scrape_software_documentation(self, software_name: str, max_pages: int = 10) -> Dict:
        """Main method to scrape documentation for a software"""
        logger.info(f"Starting documentation scrape for: {software_name}")
        
        # Find official website
        official_urls = self.search_official_website(software_name)
        
        if not official_urls:
            # Try alternative approach - search via common documentation sites
            logger.info("No official site found via direct search, trying common documentation hosts...")
            official_urls = self.try_documentation_hosts(software_name)
        
        all_documentation = {
            "software_name": software_name,
            "official_urls": official_urls,
            "documentation_pages": [],
            "total_pages_scraped": 0,
            "scraped_at": time.time()
        }
        
        # For each official URL, find and scrape documentation
        for base_url in official_urls[:3]:  # Limit to first 3 official URLs
            logger.info(f"Checking documentation for {base_url}")
            
            # Find documentation links
            doc_links = self.find_documentation_links(base_url)
            
            if not doc_links:
                # If no specific doc links found, try to scrape the main page as documentation
                doc_links = [base_url]
            
            # Scrape each documentation page (limit to max_pages)
            pages_to_scrape = doc_links[:max_pages]
            for url in pages_to_scrape:
                logger.info(f"Scraping: {url}")
                page_data = self.scrape_documentation_page(url)
                if page_data.get("content") and not page_data.get("error"):
                    all_documentation["documentation_pages"].append(page_data)
                    all_documentation["total_pages_scraped"] += 1
                
                # Be respectful - add delay between requests
                time.sleep(1)
        
        logger.info(f"Completed scraping for {software_name}. Found {all_documentation['total_pages_scraped']} documentation pages.")
        return all_documentation
    
    def try_documentation_hosts(self, software_name: str) -> List[str]:
        """Try to find documentation on common hosting platforms"""
        hosts = [
            f"https://docs.{software_name.lower()}.org",
            f"https://docs.{software_name.lower()}.com",
            f"https://{software_name.lower()}.readthedocs.io",
            f"https://{software_name.lower()}.github.io",
            f"https://github.com/{software_name.lower()}/{software_name.lower()}",
            f"https://pypi.org/project/{software_name.lower()}/",
        ]
        
        valid_hosts = []
        for host in hosts:
            try:
                response = self.session.get(host, timeout=5)
                if response.status_code == 200:
                    valid_hosts.append(host)
                    logger.info(f"Found documentation host: {host}")
            except:
                continue
        
        return valid_hosts

# Global scraper instance
scraper = DocumentationScraper()

def scrape_software_docs(software_name: str) -> str:
    """Tool function to scrape software documentation"""
    try:
        result = scraper.scrape_software_documentation(software_name)
        return json.dumps(result, indent=2, ensure_ascii=False)
    except Exception as e:
        return json.dumps({
            "error": f"Failed to scrape documentation for {software_name}: {str(e)}",
            "software_name": software_name
        }, indent=2)

def get_documentation_summary(software_name: str) -> str:
    """Get a summary of scraped documentation"""
    try:
        result = scraper.scrape_software_documentation(software_name, max_pages=5)
        summary = {
            "software_name": result["software_name"],
            "official_urls": result["official_urls"],
            "total_pages_found": result["total_pages_scraped"],
            "documentation_titles": [page.get("title", "Untitled") for page in result["documentation_pages"][:5]],
            "scraped_at": result["scraped_at"]
        }
        return json.dumps(summary, indent=2, ensure_ascii=False)
    except Exception as e:
        return json.dumps({
            "error": f"Failed to get documentation summary: {str(e)}",
            "software_name": software_name
        }, indent=2)