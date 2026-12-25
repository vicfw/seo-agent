import asyncio
from uuid import uuid4
from collections import defaultdict
import sys

from langgraph.graph import END, START, StateGraph
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command, interrupt

from seo_agent.agent.state import AgentState
from seo_agent.ai.client import ask_llm
from seo_agent.ai.fixer import generate_page_fixes
from seo_agent.crawler.crawler import crawl_site
from seo_agent.seo.auditor import PAGE_CHECKS, calculate_score
from seo_agent.seo.checks.sitewide import check_sitewide
from seo_agent.seo.models import AuditReport, SEOIssue
from seo_agent.ai.competitor import analyze_competitors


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

async def analyze_competitors_node(state: AgentState) -> AgentState:
    pages = state.get("pages", [])
    competitor_urls = state.get("competitor_urls", [])
    if not pages or not competitor_urls:
        return {}
    competitor_report = await analyze_competitors(pages[0], competitor_urls)
    return {"competitor_report": competitor_report}


def route_after_fixes(state: AgentState) -> str:
    if state.get("competitor_urls"):
        return "analyze_competitors"
    return "summarize"


async def summarize_node(state: AgentState) -> AgentState:
    report = state["audit_report"]
    fix_plans = state.get("fix_plans", [])
    competitor_report = state.get("competitor_report")

    plans_text = "\n".join(f"- {plan.url}: {plan.summary}" for plan in fix_plans)
    competitor_text = ""
    if competitor_report and competitor_report.competitors_analyzed:
        gaps = "\n".join(f"  - {g}" for g in competitor_report.content_gaps)
        wins = "\n".join(f"  - {w}" for w in competitor_report.quick_wins)
        competitor_text = (
            f"\nCompetitors analyzed: {', '.join(competitor_report.competitors_analyzed)}\n"
            f"Content gaps:\n{gaps}\n"
            f"Competitor quick wins:\n{wins}\n"
        )

    prompt = (
        f"Site audited: {report.start_url}\n"
        f"Pages crawled: {report.pages_crawled}\n"
        f"Technical SEO score: {report.score}/100\n"
        f"Total issues found: {len(report.issues)}\n\n"
        f"Generated fix plans:\n{plans_text or '(none)'}\n"
        f"{competitor_text}\n"
        "Write a concise 3-to-4 bullet executive summary for the site owner explaining "
        "the highest-impact technical and competitive fixes to approve first."
    )
    summary = await ask_llm(prompt)
    return {"executive_summary": summary}

async def human_approval_node(state: AgentState) -> AgentState:
    fix_plans = state.get("fix_plans", [])
    if not fix_plans:
        return {"approved": False}

    decision = interrupt(
        {
            "message": "Review and approve the proposed SEO fixes before applying.",
            "fix_plans": [plan.model_dump() for plan in fix_plans],
        }
    )
    approved = bool(decision.get("approved", False)) if isinstance(decision, dict) else bool(decision)
    return {"approved": approved}


async def apply_fixes_node(state: AgentState) -> AgentState:
    if not state.get("approved"):
        return {"applied_actions": []}

    applied: list[str] = []
    for plan in state.get("fix_plans", []):
        for action in plan.actions:
            applied.append(
                f"[DRY-RUN APPLIED] {plan.url} | {action.field} ({action.issue_code}): {action.proposed_value}"
            )
    return {"applied_actions": applied}


def build_seo_graph(checkpointer=None):
    builder = StateGraph(AgentState)
    builder.add_node("crawl_and_audit", crawl_and_audit_node)
    builder.add_node("generate_fixes", generate_fixes_node)
    builder.add_node("analyze_competitors", analyze_competitors_node)
    builder.add_node("summarize", summarize_node)
    builder.add_node("human_approval", human_approval_node)
    builder.add_node("apply_fixes", apply_fixes_node)
    builder.add_edge(START, "crawl_and_audit")
    builder.add_edge("crawl_and_audit", "generate_fixes")
    builder.add_conditional_edges(
        "generate_fixes",
        route_after_fixes,
        {
            "analyze_competitors": "analyze_competitors",
            "summarize": "summarize",
        },
    )
    builder.add_edge("analyze_competitors", "summarize")
    builder.add_edge("summarize", "human_approval")
    builder.add_edge("human_approval", "apply_fixes")
    builder.add_edge("apply_fixes", END)
    return builder.compile(checkpointer=checkpointer or MemorySaver())


async def _demo(url: str, competitor_urls: list[str]) -> None:
    graph = build_seo_graph()
    config = {"configurable": {"thread_id": str(uuid4())}}
    result = await graph.ainvoke(
        {"url": url, "max_pages": 3, "competitor_urls": competitor_urls},
        config=config,
    )
    report = result["audit_report"]
    print(f"Audited {report.start_url} — Score: {report.score}/100 ({len(report.issues)} issues)")
    print("\n=== Executive Summary ===")
    print(result["executive_summary"])
    if "__interrupt__" in result:
        print("\n⏸️  Agent paused for human approval!")
        for plan in result.get("fix_plans", []):
            print(f"\nProposed fixes for {plan.url}:")
            for action in plan.actions:
                print(f"  - [{action.field}] {action.proposed_value}")
        answer = input("\nApprove these SEO fixes? (y/n): ").strip().lower()
        final_state = await graph.ainvoke(
            Command(resume={"approved": answer == "y"}),
            config=config,
        )
    else:
        final_state = result
    print(f"\nApproved: {final_state.get('approved')}")
    print(f"Applied actions: {len(final_state.get('applied_actions', []))}")
    for item in final_state.get("applied_actions", []):
        print(f"  {item}")

if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "https://example.com"
    competitors = sys.argv[2:]
    asyncio.run(_demo(target, competitors))        