from fastapi import APIRouter, HTTPException
from pydantic import AnyHttpUrl, BaseModel, Field

from seo_agent.ai.content import ContentBrief, generate_content_brief
from seo_agent.ai.fixer import PageFixPlan, generate_page_fixes
from seo_agent.ai.keywords import (
    KeywordResearchReport,
    SearchIntent,
    analyze_keywords,
)
from seo_agent.crawler.crawler import crawl_site
from seo_agent.seo.auditor import PAGE_CHECKS
from seo_agent.seo.models import SEOIssue

router = APIRouter(prefix="/ai", tags=["ai"])


class FixPageRequest(BaseModel):
    url: AnyHttpUrl


class KeywordRequest(BaseModel):
    seed: str = Field(min_length=2, max_length=120)
    limit: int = Field(default=15, ge=3, le=25)


class ContentBriefRequest(BaseModel):
    target_keyword: str = Field(min_length=2, max_length=120)
    search_intent: SearchIntent = SearchIntent.INFORMATIONAL
    secondary_keywords: list[str] = []
    site_context: str | None = None


@router.post("/fixes", response_model=PageFixPlan, summary="Generate AI SEO fixes for a page")
async def create_page_fixes(request: FixPageRequest) -> PageFixPlan:
    pages = await crawl_site(str(request.url), max_pages=1)
    if not pages:
        raise HTTPException(status_code=502, detail="Could not crawl the requested URL.")

    page = pages[0]
    issues: list[SEOIssue] = []
    for check in PAGE_CHECKS:
        issues.extend(check(page))

    return await generate_page_fixes(page, issues)


@router.post("/keywords", response_model=KeywordResearchReport, summary="Analyze keywords & search intent")
async def create_keyword_research(request: KeywordRequest) -> KeywordResearchReport:
    return await analyze_keywords(request.seed, limit=request.limit)


@router.post("/content-brief", response_model=ContentBrief, summary="Generate an SEO content brief")
async def create_content_brief(request: ContentBriefRequest) -> ContentBrief:
    return await generate_content_brief(
        target_keyword=request.target_keyword,
        search_intent=request.search_intent,
        secondary_keywords=request.secondary_keywords,
        site_context=request.site_context,
    )