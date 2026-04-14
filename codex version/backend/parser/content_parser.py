from bs4 import BeautifulSoup
from markdownify import markdownify as to_markdown


UNWANTED_SELECTORS = [
    "script",
    "style",
    "nav",
    "footer",
    "aside",
    ".sidebar",
    ".navigation",
    ".toc",
]


def clean_html(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")

    for selector in UNWANTED_SELECTORS:
        for tag in soup.select(selector):
            tag.decompose()

    main_content = soup.find("main") or soup.body or soup
    cleaned = BeautifulSoup(str(main_content), "html.parser")
    return str(cleaned)


def html_to_markdown(html: str) -> str:
    markdown = to_markdown(
        html,
        heading_style="ATX",
        bullets="-",
        strip=["img"],
    )
    return "\n".join(line.rstrip() for line in markdown.splitlines()).strip()

