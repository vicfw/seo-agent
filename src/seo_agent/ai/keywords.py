import asyncio
from enum import StrEnum
import sys
from typing import Protocol

import httpx
from pydantic import BaseModel

from seo_agent.ai.client import ask_structured

AUTOCOMPLETE_URL = "https://suggestqueries.google.com/complete/search"

KEYWORDS_SYSTEM_PROMPT = (
    "You are a senior SEO strategist. "
    "Given a seed topic and real search autocomplete queries, "
    "classify each query's search intent (informational, commercial, transactional, or navigational), "
    "group related queries into 2 to 5 clean topic clusters, "
    "and recommend the best page type for each cluster (e.g. 'how-to guide', 'checklist', 'comparison page', 'service landing page')."
)


class SearchIntent(StrEnum):
    INFORMATIONAL = "informational"
    COMMERCIAL = "commercial"
    TRANSACTIONAL = "transactional"
    NAVIGATIONAL = "navigational"


class KeywordItem(BaseModel):
    keyword: str
    intent: SearchIntent


class KeywordCluster(BaseModel):
    topic: str
    primary_intent: SearchIntent
    recommended_page_type: str
    keywords: list[KeywordItem]


class KeywordResearchReport(BaseModel):
    seed: str
    raw_suggestions_count: int
    clusters: list[KeywordCluster]


class KeywordSource(Protocol):
    async def fetch_suggestions(self, seed: str, limit: int = 15) -> list[str]: ...


class GoogleAutocompleteSource:
    async def fetch_suggestions(self, seed: str, limit: int = 15) -> list[str]:
        params = {"client": "firefox", "q": seed}
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(AUTOCOMPLETE_URL, params=params)
                response.raise_for_status()
                data = response.json()
        except httpx.HTTPError:
            return []

        if isinstance(data, list) and len(data) > 1 and isinstance(data[1], list):
            return [str(item) for item in data[1][:limit]]
        return []


async def analyze_keywords(
    seed: str,
    source: KeywordSource | None = None,
    limit: int = 15,
) -> KeywordResearchReport:
    provider = source or GoogleAutocompleteSource()
    suggestions = await provider.fetch_suggestions(seed, limit=limit)

    queries = suggestions if suggestions else [seed]
    queries_text = "\n".join(f"- {q}" for q in queries)

    prompt = (
        f"Seed keyword: {seed}\n"
        f"Raw suggestions count: {len(suggestions)}\n\n"
        f"Search queries to analyze and cluster:\n{queries_text}\n\n"
        "Return a KeywordResearchReport with raw_suggestions_count set to "
        f"{len(suggestions)}."
    )

    return await ask_structured(
        prompt=prompt,
        response_model=KeywordResearchReport,
        system=KEYWORDS_SYSTEM_PROMPT,
    )


if __name__ == "__main__":
    seed_arg = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "technical seo audit"
    report = asyncio.run(analyze_keywords(seed_arg))
    print(report.model_dump_json(indent=2))