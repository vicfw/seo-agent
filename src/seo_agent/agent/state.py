from typing import TypedDict

from seo_agent.ai.fixer import PageFixPlan
from seo_agent.crawler.models import PageData
from seo_agent.seo.models import AuditReport


class AgentState(TypedDict, total=False):
    url: str
    max_pages: int
    pages: list[PageData]
    audit_report: AuditReport
    fix_plans: list[PageFixPlan]
    executive_summary: str