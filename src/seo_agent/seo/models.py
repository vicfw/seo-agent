from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class Severity(StrEnum):
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"


class SEOIssue(BaseModel):
    code: str
    severity: Severity
    url: str
    message: str
    details: dict[str, Any] = {}


class AuditReport(BaseModel):
    start_url: str
    pages_crawled: int
    score: int = Field(default=100, ge=0, le=100)
    issues: list[SEOIssue] = []


if __name__ == "__main__":
    sample_issue = SEOIssue(
        code="multiple_h1",
        severity=Severity.WARNING,
        url="https://www.python.org/",
        message="Page has 5 H1 tags; recommended is 1.",
        details={"count": 5},
    )
    report = AuditReport(
        start_url="https://www.python.org/",
        pages_crawled=10,
        score=90,
        issues=[sample_issue],
    )
    print(report.model_dump_json(indent=2))