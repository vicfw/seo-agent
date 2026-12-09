import asyncio
import sys

from selectolax.lexbor import LexborHTMLParser

from seo_agent.crawler.fetcher import fetch_page
from seo_agent.crawler.models import PageData


def parse_page(url: str, html: str) -> PageData:
    tree = LexborHTMLParser(html)

    title_node = tree.css_first("title")
    meta_node = tree.css_first('meta[name="description"]')

    return PageData(
        url=url,
        title=title_node.text(strip=True) if title_node else None,
        meta_description=meta_node.attributes.get("content") if meta_node else None,
        h1=[node.text(strip=True) for node in tree.css("h1")],
        h2=[node.text(strip=True) for node in tree.css("h2")],
    )


async def main() -> None:
    url = sys.argv[1] if len(sys.argv) > 1 else "https://example.com"
    result = await fetch_page(url)
    page = parse_page(result.final_url, result.html)
    print(page.model_dump_json(indent=2))


if __name__ == "__main__":
    asyncio.run(main())