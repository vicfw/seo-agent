from fastapi import APIRouter
from pydantic import AnyHttpUrl, BaseModel, Field

from seo_agent.seo.auditor import run_audit
from seo_agent.seo.models import AuditReport

router = APIRouter(tags=["audit"])


class AuditRequest(BaseModel):
    url: AnyHttpUrl
    max_pages: int = Field(default=10, ge=1, le=50)


@router.post("/audit", response_model=AuditReport, summary="Run a technical SEO audit")
async def create_audit(request: AuditRequest) -> AuditReport:
    return await run_audit(str(request.url), max_pages=request.max_pages)