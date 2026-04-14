import logging
from bs4 import BeautifulSoup, Tag
from markdownify import markdownify as md
from typing import Dict, List
import re

logger = logging.getLogger(__name__)


class ContentParser:
    def __init__(self):
        self.unwanted_tags = [
            "script",
            "style",
            "nav",
            "footer",
            "header",
            "sidebar",
            "aside",
            "noscript",
            "iframe",
            "form",
            "button",
            "input",
        ]
        self.unwanted_classes = [
            "nav",
            "navigation",
            "menu",
            "sidebar",
            "footer",
            "header",
            "breadcrumb",
            "toc",
            "table-of-contents",
            "comments",
            "social",
        ]

    def clean_html(self, html: str) -> str:
        soup = BeautifulSoup(html, "html.parser")

        for tag in self.unwanted_tags:
            for element in soup.find_all(tag):
                element.decompose()

        for class_name in self.unwanted_classes:
            for element in soup.find_all(
                class_=lambda x: x and class_name in x.lower()
            ):
                element.decompose()

        for element in soup.find_all(
            attrs={
                "id": lambda x: x
                and any(
                    pattern in x.lower()
                    for pattern in ["nav", "menu", "sidebar", "footer", "header"]
                )
            }
        ):
            element.decompose()

        for element in soup.find_all(
            "div",
            class_=lambda x: x
            and any(
                pattern in " ".join(x).lower() for pattern in ["nav", "menu", "sidebar"]
            ),
        ):
            element.decompose()

        return str(soup)

    def extract_main_content(self, html: str) -> str:
        soup = BeautifulSoup(html, "html.parser")

        main_content = None

        for tag in ["main", "article", "content", "documentation", "docs"]:
            main_content = soup.find(tag)
            if main_content:
                logger.info(f"Found main content in <{tag}> tag")
                break

        if not main_content:
            main_content = soup.find(
                "div",
                class_=lambda x: x
                and any(
                    pattern in " ".join(x).lower()
                    for pattern in ["content", "documentation", "main", "docs"]
                ),
            )

        if not main_content:
            main_content = soup.body if soup.body else soup
            logger.info("Using body tag as main content")

        return str(main_content)

    def html_to_markdown(self, html: str) -> str:
        try:
            markdown = md(
                html,
                heading_style="ATX",
                code_language社群=lambda x: x.get("class", [""])[0]
                if x.get("class")
                else "python",
                bullets="-",
                strip=["script", "style", "nav", "footer", "header"],
            )
            return markdown
        except Exception as e:
            logger.error(f"Error converting HTML to markdown: {e}")
            return ""

    def parse(self, html: str) -> str:
        cleaned_html = self.clean_html(html)
        main_content = self.extract_main_content(cleaned_html)
        markdown = self.html_to_markdown(main_content)

        markdown = self.clean_markdown(markdown)

        return markdown

    def clean_markdown(self, markdown: str) -> str:
        lines = markdown.split("\n")
        cleaned_lines = []
        prev_empty = False

        for line in lines:
            stripped = line.strip()

            if not stripped:
                if not prev_empty:
                    cleaned_lines.append("")
                    prev_empty = True
                continue

            prev_empty = False

            if stripped.startswith("## See Also") or stripped.startswith("## Related"):
                break

            cleaned_lines.append(line)

        result = "\n".join(cleaned_lines)
        result = re.sub(r"\n{3,}", "\n\n", result)

        return result.strip()


def parse_pages(pages: Dict[str, str]) -> Dict[str, str]:
    parser = ContentParser()
    parsed_pages = {}

    for url, html in pages.items():
        logger.info(f"Parsing: {url}")
        markdown = parser.parse(html)
        parsed_pages[url] = markdown

    logger.info(f"Parsed {len(parsed_pages)} pages")
    return parsed_pages


def chunk_text(text: str, chunk_size: int = 800) -> List[str]:
    words = text.split()
    chunks = []
    current_chunk = []
    current_word_count = 0

    for word in words:
        current_chunk.append(word)
        current_word_count += 1

        if current_word_count >= chunk_size:
            chunks.append(" ".join(current_chunk))
            current_chunk = []
            current_word_count = 0

    if current_chunk:
        chunks.append(" ".join(current_chunk))

    return chunks
