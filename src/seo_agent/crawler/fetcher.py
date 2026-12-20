import asyncio
import sys
from datetime import datetime, timezone

import httpx

from seo_agent.crawler.models import FetchResult

USER_AGENT = "SEOAgentBot/0.1"


def create_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(
        follow_redirects=True,
        timeout=10.0,
        headers={"User-Agent": USER_AGENT},
    )


async def fetch_page(
    url: str,
    client: httpx.AsyncClient | None = None,
) -> FetchResult:
    if client is not None:
        response = await client.get(url)
    else:
        async with create_client() as temp_client:
            response = await temp_client.get(url)

    return FetchResult(
        url=url,
        final_url=str(response.url),
        status_code=response.status_code,
        content_type=response.headers.get("content-type"),
        html=response.text,
        elapsed_ms=response.elapsed.total_seconds() * 1000,
        fetched_at=datetime.now(timezone.utc),
    )


async def main() -> None:
    url = sys.argv[1] if len(sys.argv) > 1 else "https://example.com"
    result = await fetch_page(url)

    print(result.model_dump(exclude={"html"}))
    print("HTML length:", len(result.html))


if __name__ == "__main__":
    asyncio.run(main())