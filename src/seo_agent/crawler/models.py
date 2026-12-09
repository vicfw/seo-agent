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