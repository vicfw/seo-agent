import asyncio
import sys

from seo_agent.crawler.fetcher import fetch_page
from seo_agent.crawler.models import PageData
from seo_agent.crawler.parser import parse_page
from seo_agent.seo.models import SEOIssue, Severity

TITLE_MIN = 10
TITLE_MAX = 60
META_DESC_MIN = 50
META_DESC_MAX = 160


def check_metadata(page: PageData) -> list[SEOIssue]:
    issues: list[SEOIssue] = []

    title = (page.title or "").strip()
    if not title:
        issues.append(
            SEOIssue(
                code="missing_title",
                severity=Severity.CRITICAL,
                url=page.url,
                message="Page is missing a <title> tag.",
            )
        )
    elif len(title) < TITLE_MIN:
        issues.append(
            SEOIssue(
                code="title_too_short",
                severity=Severity.WARNING,
                url=page.url,
                message=f"Title is too short ({len(title)} chars; recommended {TITLE_MIN}-{TITLE_MAX}).",
                details={"length": len(title), "title": title},
            )
        )
    elif len(title) > TITLE_MAX:
        issues.append(
            SEOIssue(
                code="title_too_long",
                severity=Severity.WARNING,
                url=page.url,
                message=f"Title is too long ({len(title)} chars; recommended {TITLE_MIN}-{TITLE_MAX}).",
                details={"length": len(title), "title": title},
            )
        )

    desc = (page.meta_description or "").strip()
    if not desc:
        issues.append(
            SEOIssue(
                code="missing_meta_description",
                severity=Severity.WARNING,
                url=page.url,
                message="Page is missing a meta description.",
            )
        )
    elif len(desc) < META_DESC_MIN:
        issues.append(
            SEOIssue(
                code="meta_description_too_short",
                severity=Severity.INFO,
                url=page.url,
                message=f"Meta description is short ({len(desc)} chars; recommended {META_DESC_MIN}-{META_DESC_MAX}).",
                details={"length": len(desc)},
            )
        )
    elif len(desc) > META_DESC_MAX:
        issues.append(
            SEOIssue(
                code="meta_description_too_long",
                severity=Severity.WARNING,
                url=page.url,
                message=f"Meta description is too long ({len(desc)} chars; recommended {META_DESC_MIN}-{META_DESC_MAX}).",
                details={"length": len(desc)},
            )
        )

    return issues


async def main() -> None:
    url = sys.argv[1] if len(sys.argv) > 1 else "https://example.com"
    result = await fetch_page(url)
    page = parse_page(result.final_url, result.html)
    issues = check_metadata(page)

    print(f"Found {len(issues)} metadata issues on {page.url}:")
    for issue in issues:
        print(f"- [{issue.severity}] {issue.code}: {issue.message}")


if __name__ == "__main__":
    asyncio.run(main())