import asyncio
import sys

from pydantic import BaseModel, Field

from seo_agent.ai.client import ask_structured
from seo_agent.ai.keywords import SearchIntent

CONTENT_SYSTEM_PROMPT = (
    "You are a senior SEO content strategist and editor. "
    "Create a practical, search-intent-matched SEO content brief for the given target keyword. "
    "Keep title under 60 characters, meta_description under 160 characters, "
    "url_slug lowercase with hyphens only, "
    "include 4 to 6 concrete H2 outline sections with specific talking points, "
    "3 to 5 concise FAQs, and a tight 2-to-3 sentence draft_intro."
)


class OutlineSection(BaseModel):
    heading: str
    key_points: list[str]


class FAQItem(BaseModel):
    question: str
    answer: str


class ContentBrief(BaseModel):
    target_keyword: str
    search_intent: SearchIntent
    url_slug: str
    title: str = Field(max_length=60)
    meta_description: str = Field(max_length=160)
    h1: str
    outline: list[OutlineSection]
    faqs: list[FAQItem]
    draft_intro: str


async def generate_content_brief(
    target_keyword: str,
    search_intent: SearchIntent = SearchIntent.INFORMATIONAL,
    secondary_keywords: list[str] | None = None,
    site_context: str | None = None,
) -> ContentBrief:
    secondary_text = (
        ", ".join(secondary_keywords) if secondary_keywords else "(none provided)"
    )
    context_text = site_context or "General B2B/SaaS audience"

    prompt = (
        f"Target keyword: {target_keyword}\n"
        f"Search intent: {search_intent.value}\n"
        f"Secondary keywords to weave in naturally: {secondary_text}\n"
        f"Site / audience context: {context_text}\n\n"
        "Return a complete ContentBrief JSON object."
    )

    return await ask_structured(
        prompt=prompt,
        response_model=ContentBrief,
        system=CONTENT_SYSTEM_PROMPT,
    )


if __name__ == "__main__":
    keyword = (
        " ".join(sys.argv[1:])
        if len(sys.argv) > 1
        else "technical seo audit checklist"
    )
    brief = asyncio.run(
        generate_content_brief(
            target_keyword=keyword,
            search_intent=SearchIntent.INFORMATIONAL,
            secondary_keywords=["site crawl", "core web vitals", "canonical tags"],
        )
    )
    print(brief.model_dump_json(indent=2))