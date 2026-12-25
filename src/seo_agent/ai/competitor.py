import asyncio

from pydantic import BaseModel

from seo_agent.ai.client import ask_structured
from seo_agent.crawler.crawler import crawl_site
from seo_agent.crawler.models import PageData

COMPETITOR_SYSTEM_PROMPT = (
    "You are a senior SEO strategist performing a competitor gap analysis. "
    "Compare the target page against the crawled competitor pages (titles, meta descriptions, "
    "H1/H2 headings, and internal link structure). "
    "Be specific and grounded only in the crawled data provided."
)


class CompetitorGapReport(BaseModel):
    target_url: str
    competitors_analyzed: list[str]
    competitor_strengths: list[str]
    content_gaps: list[str]
    quick_wins: list[str]


def _format_page(label: str, page: PageData) -> str:
    h1s = ", ".join(page.h1) if page.h1 else "(none)"
    h2s = ", ".join(page.h2[:10]) if page.h2 else "(none)"
    return (
        f"### {label}: {page.url}\n"
        f"- Title: {page.title or '(missing)'}\n"
        f"- Meta description: {page.meta_description or '(missing)'}\n"
        f"- H1s: {h1s}\n"
        f"- H2s (up to 10): {h2s}\n"
        f"- Internal links count: {len(page.internal_links)}\n"
    )


async def analyze_competitors(
    target_page: PageData,
    competitor_urls: list[str],
) -> CompetitorGapReport:
    results = await asyncio.gather(
        *(crawl_site(url, max_pages=1) for url in competitor_urls[:3])
    )
    competitor_pages = [pages[0] for pages in results if pages]

    if not competitor_pages:
        return CompetitorGapReport(
            target_url=target_page.url,
            competitors_analyzed=[],
            competitor_strengths=[],
            content_gaps=[],
            quick_wins=["Could not crawl any of the provided competitor URLs."],
        )

    blocks = [_format_page("Target Page", target_page)]
    for idx, comp in enumerate(competitor_pages, start=1):
        blocks.append(_format_page(f"Competitor {idx}", comp))

    prompt = (
        "\n".join(blocks)
        + "\nReturn a CompetitorGapReport comparing the Target Page against the competitors, "
        "highlighting competitor_strengths, content_gaps, and concrete quick_wins."
    )

    return await ask_structured(
        prompt=prompt,
        response_model=CompetitorGapReport,
        system=COMPETITOR_SYSTEM_PROMPT,
    )