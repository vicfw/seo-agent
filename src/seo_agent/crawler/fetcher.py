import asyncio
import sys

import httpx

USER_AGENT = "SEOAgentBot/0.1"


async def fetch_page(url: str) -> httpx.Response:
    async with httpx.AsyncClient(
        follow_redirects=True,
        timeout=10.0,
        headers={"User-Agent": USER_AGENT},
    ) as client:
        return await client.get(url)


async def main() -> None:
    url = sys.argv[1] if len(sys.argv) > 1 else "https://example.com"
    response = await fetch_page(url)

    print("Status:", response.status_code)
    print("Final URL:", response.url)
    print("Content-Type:", response.headers.get("content-type"))
    print("HTML length:", len(response.text))
    print(response.text[:200])


if __name__ == "__main__":
    asyncio.run(main())