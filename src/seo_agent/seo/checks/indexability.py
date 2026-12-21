import asyncio
import sys

from seo_agent.crawler.fetcher import fetch_page
from seo_agent.crawler.models import PageData
from seo_agent.crawler.parser import parse_page
from seo_agent.crawler.urls import normalize_url
from seo_agent.seo.models import SEOIssue, Severity


def check_indexability(page: PageData) -> list[SEOIssue]:
    issues: list[SEOIssue] = []

    if page.status_code >= 400:
        issues.append(
            SEOIssue(
                code="http_error",
                severity=Severity.CRITICAL,
                url=page.url,
                message=f"Page returned HTTP status {page.status_code}.",
                details={"status_code": page.status_code},
            )
        )

    robots = (page.meta_robots or "").lower()
    if "noindex" in robots:
        issues.append(
            SEOIssue(
                code="noindex_page",
                severity=Severity.WARNING,
                url=page.url,
                message="Page has a 'noindex' meta robots directive.",
                details={"meta_robots": page.meta_robots},
            )
        )

    canonical = (page.canonical or "").strip()
    if not canonical:
        issues.append(
            SEOIssue(
                code="missing_canonical",
                severity=Severity.INFO,
                url=page.url,
                message="Page is missing a canonical link tag.",
            )
        )
    else:
        normalized_canonical = normalize_url(canonical, base=page.url)
        normalized_url = normalize_url(page.url)
        if normalized_canonical and normalized_url and normalized_canonical != normalized_url:
            issues.append(
                SEOIssue(
                    code="canonical_mismatch",
                    severity=Severity.INFO,
                    url=page.url,
                    message=f"Canonical URL points to a different page ({normalized_canonical}).",
                    details={"canonical": normalized_canonical},
                )
            )

    return issues


async def main() -> None:
    url = sys.argv[1] if len(sys.argv) > 1 else "https://example.com/nope"
    result = await fetch_page(url)
    page = parse_page(result.final_url, result.html, status_code=result.status_code)
    issues = check_indexability(page)

    print(f"Found {len(issues)} indexability issues on {page.url} (status {page.status_code}):")
    for issue in issues:
        print(f"- [{issue.severity}] {issue.code}: {issue.message}")


if __name__ == "__main__":
    asyncio.run(main())