import asyncio
import sys

from pydantic import BaseModel, Field

from seo_agent.ai.client import ask_structured
from seo_agent.crawler.crawler import crawl_site
from seo_agent.crawler.models import PageData
from seo_agent.seo.auditor import PAGE_CHECKS
from seo_agent.seo.models import SEOIssue

FIXER_SYSTEM_PROMPT = (
    "You are a senior technical SEO specialist. "
    "Given a web page's extracted SEO data and its detected issues, "
    "propose concrete, ready-to-publish fixes. "
    "Only suggest changes for fields that actually have issues — "
    "leave suggested_title, suggested_meta_description, and suggested_h1 as null "
    "when that field has no issue. "
    "Keep suggested_title under 60 characters and suggested_meta_description under 160 characters."
)


class FixAction(BaseModel):
    issue_code: str
    field: str
    current_value: str | None = None
    proposed_value: str
    reason: str


class PageFixPlan(BaseModel):
    url: str
    summary: str
    suggested_title: str | None = Field(default=None, max_length=60)
    suggested_meta_description: str | None = Field(default=None, max_length=160)
    suggested_h1: str | None = None
    actions: list[FixAction] = []


def _build_fix_prompt(page: PageData, issues: list[SEOIssue]) -> str:
    issues_text = "\n".join(
        f"- [{issue.severity}] {issue.code}: {issue.message}"
        for issue in issues
    )
    h1_text = ", ".join(page.h1) if page.h1 else "(none)"
    h2_text = ", ".join(page.h2[:8]) if page.h2 else "(none)"

    return (
        f"Page URL: {page.url}\n"
        f"Status code: {page.status_code}\n"
        f"Current title: {page.title or '(missing)'}\n"
        f"Current meta description: {page.meta_description or '(missing)'}\n"
        f"Current H1s: {h1_text}\n"
        f"Sample H2s: {h2_text}\n\n"
        f"Detected SEO issues:\n{issues_text}\n\n"
        "Generate a PageFixPlan with concrete fixes for these issues."
    )


async def generate_page_fixes(
    page: PageData,
    issues: list[SEOIssue],
) -> PageFixPlan:
    if not issues:
        return PageFixPlan(
            url=page.url,
            summary="No technical SEO issues found on this page.",
            actions=[],
        )

    prompt = _build_fix_prompt(page, issues)
    return await ask_structured(
        prompt=prompt,
        response_model=PageFixPlan,
        system=FIXER_SYSTEM_PROMPT,
    )


async def _demo(url: str) -> None:
    pages = await crawl_site(url, max_pages=1)
    if not pages:
        print(f"Could not crawl {url}")
        return

    page = pages[0]
    issues: list[SEOIssue] = []
    for check in PAGE_CHECKS:
        issues.extend(check(page))

    print(f"Crawled {page.url} — found {len(issues)} issue(s):")
    for issue in issues:
        print(f"  - [{issue.severity}] {issue.code}: {issue.message}")

    print("\nGenerating AI fix plan...")
    plan = await generate_page_fixes(page, issues)
    print(plan.model_dump_json(indent=2))


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "https://example.com"
    asyncio.run(_demo(target))