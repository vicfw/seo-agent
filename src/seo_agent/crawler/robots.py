import asyncio
import sys
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

import httpx

from seo_agent.crawler.fetcher import USER_AGENT, create_client


class RobotsChecker:
    def __init__(self, parser: RobotFileParser | None) -> None:
        self._parser = parser

    def can_fetch(self, url: str) -> bool:
        if self._parser is None:
            return True
        return self._parser.can_fetch(USER_AGENT, url)

    def sitemaps(self) -> list[str]:
        if self._parser is None:
            return []
        return self._parser.site_maps() or []


async def load_robots(start_url: str, client: httpx.AsyncClient) -> RobotsChecker:
    parts = urlsplit(start_url)
    robots_url = f"{parts.scheme}://{parts.netloc}/robots.txt"

    try:
        response = await client.get(robots_url)
    except httpx.HTTPError:
        return RobotsChecker(None)

    if response.status_code != 200:
        return RobotsChecker(None)

    parser = RobotFileParser()
    parser.parse(response.text.splitlines())
    return RobotsChecker(parser)


async def main() -> None:
    url = sys.argv[1] if len(sys.argv) > 1 else "https://www.python.org"
    async with create_client() as client:
        robots = await load_robots(url, client)

    for path in ["/", "/about/", "/webstats/"]:
        target = f"{url.rstrip('/')}{path}"
        print(f"{target:40} -> allowed={robots.can_fetch(target)}")
    print("Sitemaps:", robots.sitemaps())


if __name__ == "__main__":
    asyncio.run(main())