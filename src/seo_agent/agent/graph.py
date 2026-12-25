import asyncio
from collections import defaultdict
import sys

from langgraph.graph import END, START, StateGraph

from seo_agent.agent.state import AgentState
from seo_agent.ai.client import ask_llm
from seo_agent.ai.fixer import generate_page_fixes
from seo_agent.crawler.crawler import crawl_site
from seo_agent.seo.auditor import PAGE_CHECKS, calculate_score
from seo_agent.seo.checks.sitewide import check_sitewide
from seo_agent.seo.models import AuditReport, SEOIssue


async def crawl_and_audit_node(state: AgentState) -> AgentState:
    url = state["url"]
    max_pages = state.get("max_pages", 5)

    pages = await crawl_site(url, max_pages=max_pages)
    issues: list[SEOIssue] = []
    for page in pages:
        for check in PAGE_CHECKS:
            issues.extend(check(page))
    issues.extend(check_sitewide(pages))

    score = calculate_score(issues, len(pages))
    report = AuditReport(
        start_url=url,
        pages_crawled=len(pages),
        score=score,
        issues=issues,
    )
    return {"pages": pages, "audit_report": report}


async def generate_fixes_node(state: AgentState) -> AgentState:
    pages = state.get("pages", [])
    report = state["audit_report"]

    issues_by_url: dict[str, list[SEOIssue]] = defaultdict(list)
    for issue in report.issues:
        issues_by_url[issue.url].append(issue)

    pages_with_issues = [p for p in pages if issues_by_url.get(p.url)][:3]
    if not pages_with_issues:
        return {"fix_plans": []}

    plans = await asyncio.gather(
        *(generate_page_fixes(p, issues_by_url[p.url]) for p in pages_with_issues)
    )
    return {"fix_plans": list(plans)}


async def summarize_node(state: AgentState) -> AgentState:
    report = state["audit_report"]
    fix_plans = state.get("fix_plans", [])

    plans_text = "\n".join(f"- {plan.url}: {plan.summary}" for plan in fix_plans)
    prompt = (
        f"Site audited: {report.start_url}\n"
        f"Pages crawled: {report.pages_crawled}\n"
        f"Technical SEO score: {report.score}/100\n"
        f"Total issues found: {len(report.issues)}\n\n"
        f"Generated fix plans:\n{plans_text or '(none)'}\n\n"
        "Write a concise 3-bullet executive summary for the site owner explaining "
        "the highest-impact fixes to approve first."
    )
    summary = await ask_llm(prompt)
    return {"executive_summary": summary}


def build_seo_graph():
    builder = StateGraph(AgentState)
    builder.add_node("crawl_and_audit", crawl_and_audit_node)
    builder.add_node("generate_fixes", generate_fixes_node)
    builder.add_node("summarize", summarize_node)

    builder.add_edge(START, "crawl_and_audit")
    builder.add_edge("crawl_and_audit", "generate_fixes")
    builder.add_edge("generate_fixes", "summarize")
    builder.add_edge("summarize", END)

    return builder.compile()


async def _demo(url: str) -> None:
    graph = build_seo_graph()
    final_state = await graph.ainvoke({"url": url, "max_pages": 3})

    report = final_state["audit_report"]
    print(f"Audited {report.start_url} — Score: {report.score}/100 ({len(report.issues)} issues)")
    print(f"Generated {len(final_state.get('fix_plans', []))} AI fix plan(s)\n")
    print("=== Executive Summary ===")
    print(final_state["executive_summary"])


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "https://example.com"
    asyncio.run(_demo(target))