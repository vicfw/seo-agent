import asyncio
import sys

from selectolax.lexbor import LexborHTMLParser

from seo_agent.crawler.fetcher import fetch_page
from seo_agent.crawler.models import PageData
from seo_agent.crawler.urls import is_same_domain, normalize_url


def extract_internal_links(tree: LexborHTMLParser, page_url: str) -> list[str]:
    links: set[str] = set()

    for node in tree.css("a[href]"):
        href = node.attributes.get("href")
        if not href:
            continue

        normalized = normalize_url(href, base=page_url)
        if normalized and is_same_domain(normalized, page_url):
            links.add(normalized)

    return sorted(links)


def parse_page(url: str, html: str, status_code: int = 200) -> PageData:
    tree = LexborHTMLParser(html)

    title_node = tree.css_first("title")
    meta_node = tree.css_first('meta[name="description"]')
    canonical_node = tree.css_first('link[rel="canonical"]')
    robots_node = tree.css_first('meta[name="robots"]')

    return PageData(
        url=url,
        status_code=status_code,
        title=title_node.text(strip=True) if title_node else None,
        meta_description=meta_node.attributes.get("content") if meta_node else None,
        canonical=canonical_node.attributes.get("href") if canonical_node else None,
        meta_robots=robots_node.attributes.get("content") if robots_node else None,
        h1=[node.text(strip=True) for node in tree.css("h1")],
        h2=[node.text(strip=True) for node in tree.css("h2")],
        internal_links=extract_internal_links(tree, url),
    )

async def main() -> None:
    url = sys.argv[1] if len(sys.argv) > 1 else "https://example.com"
    result = await fetch_page(url)
    page = parse_page(result.final_url, result.html)
    print(page.model_dump_json(indent=2))


if __name__ == "__main__":
    asyncio.run(main())