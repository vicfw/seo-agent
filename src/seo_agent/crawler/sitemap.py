import asyncio
import sys
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit

import httpx

from seo_agent.crawler.fetcher import create_client
from seo_agent.crawler.urls import is_same_domain, normalize_url


def _parse_sitemap_xml(xml_text: str) -> tuple[bool, list[str]]:
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return False, []

    is_index = root.tag.endswith("sitemapindex")
    locs = [
        elem.text.strip()
        for elem in root.iter()
        if elem.tag.endswith("loc") and elem.text and elem.text.strip()
    ]
    return is_index, locs


async def fetch_sitemap_urls(
    start_url: str,
    client: httpx.AsyncClient,
    sitemap_urls: list[str] | None = None,
    max_urls: int = 100,
) -> list[str]:
    parts = urlsplit(start_url)
    candidates = sitemap_urls or [f"{parts.scheme}://{parts.netloc}/sitemap.xml"]

    found: list[str] = []
    seen: set[str] = set()
    to_check = list(candidates)
    checked: set[str] = set()

    while to_check and len(found) < max_urls:
        sm_url = to_check.pop(0)
        if sm_url in checked:
            continue
        checked.add(sm_url)

        try:
            response = await client.get(sm_url)
        except httpx.HTTPError:
            continue

        if response.status_code != 200:
            continue

        is_index, locs = _parse_sitemap_xml(response.text)
        if is_index:
            to_check.extend(locs[:5])
            continue

        for loc in locs:
            normalized = normalize_url(loc)
            if normalized and normalized not in seen and is_same_domain(normalized, start_url):
                seen.add(normalized)
                found.append(normalized)
                if len(found) >= max_urls:
                    break

    return found


async def main() -> None:
    url = sys.argv[1] if len(sys.argv) > 1 else "https://fastapi.tiangolo.com"
    async with create_client() as client:
        urls = await fetch_sitemap_urls(url, client, max_urls=10)

    print(f"Found {len(urls)} sitemap URLs:")
    for item in urls:
        print("-", item)


if __name__ == "__main__":
    asyncio.run(main())