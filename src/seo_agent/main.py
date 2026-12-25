from fastapi import FastAPI

from seo_agent import __version__
from seo_agent.api.health import router as health_router
from seo_agent.api.audit import router as audit_router
from seo_agent.api.ai import router as ai_router

app = FastAPI(
    title="SEO Agent",
    version=__version__,
    description="AI agent that crawls, audits and improves website SEO.",
)

app.include_router(health_router)
app.include_router(audit_router)
app.include_router(ai_router)


@app.get("/")
async def root() -> dict[str, str]:
    return {"message": "SEO Agent is running"}