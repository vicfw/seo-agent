from seo_agent.crawler.crawler import crawl_site
from seo_agent.seo.checks.headings import check_headings
from seo_agent.seo.checks.indexability import check_indexability
from seo_agent.seo.checks.metadata import check_metadata
from seo_agent.seo.checks.sitewide import check_sitewide
from seo_agent.seo.models import AuditReport, SEOIssue, Severity

PAGE_CHECKS = [check_metadata, check_headings, check_indexability]

SEVERITY_PENALTY = {
    Severity.CRITICAL: 15,
    Severity.WARNING: 5,
    Severity.INFO: 1,
}


def calculate_score(issues: list[SEOIssue], pages_crawled: int) -> int:
    if pages_crawled == 0:
        return 0
    total_penalty = sum(SEVERITY_PENALTY[issue.severity] for issue in issues)
    score = round(100 - (total_penalty / pages_crawled))
    return max(0, min(100, score))


async def run_audit(url: str, max_pages: int = 10) -> AuditReport:
    pages = await crawl_site(url, max_pages=max_pages)

    issues: list[SEOIssue] = []
    for page in pages:
        for check in PAGE_CHECKS:
            issues.extend(check(page))

    issues.extend(check_sitewide(pages))
    score = calculate_score(issues, len(pages))

    return AuditReport(
        start_url=url,
        pages_crawled=len(pages),
        score=score,
        issues=issues,
    )