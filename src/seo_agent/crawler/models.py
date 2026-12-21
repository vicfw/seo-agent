from datetime import datetime

from pydantic import BaseModel, Field


class FetchResult(BaseModel):
    url: str
    final_url: str
    status_code: int = Field(ge=100, le=599)
    content_type: str | None = None
    html: str
    elapsed_ms: float
    fetched_at: datetime


class PageData(BaseModel):
    url: str
    status_code: int = 200
    title: str | None = None
    meta_description: str | None = None
    canonical: str | None = None
    meta_robots: str | None = None
    h1: list[str] = []
    h2: list[str] = []
    internal_links: list[str] = []