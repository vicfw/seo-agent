import asyncio
import sys
import time
from collections import deque

import httpx

from seo_agent.crawler.fetcher import create_client, fetch_page
from seo_agent.crawler.models import PageData
from seo_agent.crawler.parser import parse_page
from seo_agent.crawler.robots import load_robots
from seo_agent.crawler.urls import is_same_domain, normalize_url
from seo_agent.crawler.sitemap import fetch_sitemap_urls


async def crawl_site(
    start_url: str,
    max_pages: int = 10,
    concurrency: int = 5,
    delay: float = 0.2,
) -> list[PageData]:
    seed = normalize_url(start_url)
    if not seed:
        return []

    queue: deque[str] = deque([seed])
    visited: set[str] = {seed}
    pages: list[PageData] = []
    semaphore = asyncio.Semaphore(concurrency)

    async def fetch_one(client: httpx.AsyncClient, url: str) -> tuple[PageData | None, int]:
        async with semaphore:
            try:
                result = await fetch_page(url, client=client)
            except httpx.HTTPError as err:
                print(f"Skipping {url}: {err}")
                return None

            if delay > 0:
                await asyncio.sleep(delay)

        if "text/html" not in (result.content_type or ""):
            return None

        return parse_page(result.final_url, result.html, status_code=result.status_code)

    async with create_client() as client:
        robots = await load_robots(seed, client)
        sitemap_urls = await fetch_sitemap_urls(
            seed, client, sitemap_urls=robots.sitemaps(), max_urls=max_pages
        )
        for url in sitemap_urls:
            if url not in visited:
                visited.add(url)
                queue.append(url)

        while queue and len(pages) < max_pages:
            remaining = max_pages - len(pages)
            batch: list[str] = []
            while queue and len(batch) < min(concurrency, remaining):
                url = queue.popleft()
                if robots.can_fetch(url):
                    batch.append(url)

            if not batch:
                continue

            results = await asyncio.gather(*(fetch_one(client, url) for url in batch))

            for page in results:
                if page is None:
                    continue
                pages.append(page)
                for link in page.internal_links:
                    if link not in visited and is_same_domain(link, seed):
                        visited.add(link)
                        queue.append(link)

    return pages


async def main() -> None:
    url = sys.argv[1] if len(sys.argv) > 1 else "https://www.python.org"
    max_pages = int(sys.argv[2]) if len(sys.argv) > 2 else 15
    concurrency = int(sys.argv[3]) if len(sys.argv) > 3 else 5

    start = time.perf_counter()
    pages = await crawl_site(url, max_pages=max_pages, concurrency=concurrency)
    elapsed = time.perf_counter() - start

    print(f"Crawled {len(pages)} pages in {elapsed:.2f}s (concurrency={concurrency}):")
    for page in pages:
        print(f"- {page.url} | title={page.title!r}")


if __name__ == "__main__":
    asyncio.run(main())