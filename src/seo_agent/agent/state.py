from typing import TypedDict

from seo_agent.ai.competitor import CompetitorGapReport
from seo_agent.ai.fixer import PageFixPlan
from seo_agent.crawler.models import PageData
from seo_agent.seo.models import AuditReport


class AgentState(TypedDict, total=False):
    url: str
    max_pages: int
    competitor_urls: list[str]
    pages: list[PageData]
    audit_report: AuditReport
    fix_plans: list[PageFixPlan]
    competitor_report: CompetitorGapReport
    executive_summary: str
    approved: bool
    applied_actions: list[str]