import asyncio
import sys

from seo_agent.crawler.fetcher import fetch_page
from seo_agent.crawler.models import PageData
from seo_agent.crawler.parser import parse_page
from seo_agent.seo.models import SEOIssue, Severity


def check_headings(page: PageData) -> list[SEOIssue]:
    issues: list[SEOIssue] = []

    h1_texts = [h.strip() for h in page.h1 if h.strip()]
    h2_texts = [h.strip() for h in page.h2 if h.strip()]

    if any(not h.strip() for h in page.h1):
        issues.append(
            SEOIssue(
                code="empty_h1",
                severity=Severity.INFO,
                url=page.url,
                message="Page contains an empty <h1> tag.",
            )
        )

    if not h1_texts:
        issues.append(
            SEOIssue(
                code="missing_h1",
                severity=Severity.WARNING,
                url=page.url,
                message="Page is missing an <h1> heading.",
            )
        )
    elif len(h1_texts) > 1:
        issues.append(
            SEOIssue(
                code="multiple_h1",
                severity=Severity.WARNING,
                url=page.url,
                message=f"Page has {len(h1_texts)} <h1> tags; recommended is 1.",
                details={"count": len(h1_texts), "h1": h1_texts},
            )
        )

    if not h2_texts:
        issues.append(
            SEOIssue(
                code="missing_h2",
                severity=Severity.INFO,
                url=page.url,
                message="Page has no <h2> subheadings.",
            )
        )

    return issues


async def main() -> None:
    url = sys.argv[1] if len(sys.argv) > 1 else "https://www.python.org"
    result = await fetch_page(url)
    page = parse_page(result.final_url, result.html)
    issues = check_headings(page)

    print(f"Found {len(issues)} heading issues on {page.url}:")
    for issue in issues:
        print(f"- [{issue.severity}] {issue.code}: {issue.message}")


if __name__ == "__main__":
    asyncio.run(main())