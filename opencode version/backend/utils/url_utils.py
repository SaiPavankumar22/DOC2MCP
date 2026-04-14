# Scraper utilities
import logging
from urllib.parse import urlparse, urljoin
from typing import Set, List

logger = logging.getLogger(__name__)


def is_valid_url(url: str) -> bool:
    try:
        result = urlparse(url)
        return all([result.scheme in ["http", "https"], result.netloc])
    except Exception:
        return False


def get_domain(url: str) -> str:
    parsed = urlparse(url)
    return f"{parsed.scheme}://{parsed.netloc}"


def normalize_url(url: str) -> str:
    url = url.strip()
    if url.endswith("/"):
        url = url[:-1]
    return url


def should_crawl(url: str, base_domain: str) -> bool:
    try:
        parsed = urlparse(url)
        base_parsed = urlparse(base_domain)
        return parsed.netloc == base_parsed.netloc and parsed.scheme in [
            "http",
            "https",
        ]
    except Exception:
        return False


def extract_links(html: str, base_url: str) -> List[str]:
    from bs4 import BeautifulSoup

    links = []
    soup = BeautifulSoup(html, "html.parser")

    for a_tag in soup.find_all("a", href=True):
        href = a_tag.get("href")
        if href and not href.startswith(("#", "javascript:", "mailto:", "tel:")):
            full_url = urljoin(base_url, href)
            links.append(normalize_url(full_url))

    return links


def clean_url_params(url: str) -> str:
    parsed = urlparse(url)
    return f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
