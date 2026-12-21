import asyncio
import sys
from collections import defaultdict

from seo_agent.crawler.crawler import crawl_site
from seo_agent.crawler.models import PageData
from seo_agent.crawler.urls import normalize_url
from seo_agent.seo.models import SEOIssue, Severity


def check_sitewide(pages: list[PageData]) -> list[SEOIssue]:
    issues: list[SEOIssue] = []
    if len(pages) < 2:
        return issues

    titles: dict[str, list[str]] = defaultdict(list)
    descriptions: dict[str, list[str]] = defaultdict(list)
    incoming_links: set[str] = set()

    for page in pages:
        title = (page.title or "").strip()
        if title:
            titles[title.lower()].append(page.url)

        desc = (page.meta_description or "").strip()
        if desc:
            descriptions[desc.lower()].append(page.url)

        page_norm = normalize_url(page.url)
        for link in page.internal_links:
            if link != page_norm:
                incoming_links.add(link)

    for urls in titles.values():
        if len(urls) > 1:
            for url in urls:
                issues.append(
                    SEOIssue(
                        code="duplicate_title",
                        severity=Severity.WARNING,
                        url=url,
                        message=f"Title is duplicated across {len(urls)} pages.",
                        details={"duplicates": urls},
                    )
                )

    for urls in descriptions.values():
        if len(urls) > 1:
            for url in urls:
                issues.append(
                    SEOIssue(
                        code="duplicate_meta_description",
                        severity=Severity.WARNING,
                        url=url,
                        message=f"Meta description is duplicated across {len(urls)} pages.",
                        details={"duplicates": urls},
                    )
                )

    for page in pages[1:]:
        page_norm = normalize_url(page.url)
        if page_norm and page_norm not in incoming_links:
            issues.append(
                SEOIssue(
                    code="orphan_page",
                    severity=Severity.INFO,
                    url=page.url,
                    message="No other crawled page links to this URL.",
                )
            )

    return issues


async def main() -> None:
    url = sys.argv[1] if len(sys.argv) > 1 else "https://fastapi.tiangolo.com"
    pages = await crawl_site(url, max_pages=10, concurrency=5)
    issues = check_sitewide(pages)

    print(f"Found {len(issues)} site-wide issues across {len(pages)} pages:")
    for issue in issues:
        print(f"- [{issue.severity}] {issue.code} ({issue.url}): {issue.message}")


if __name__ == "__main__":
    asyncio.run(main())