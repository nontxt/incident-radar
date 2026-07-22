"""Incident request and response bodies."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.enums import Severity, Status
from app.schemas.timeline import TimelineEntryRead


class IncidentCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=8000)
    # Service key, such as "checkout-api".
    service: str = Field(min_length=2, max_length=64)
    severity: Severity = Severity.SEV3
    assignee: str | None = Field(default=None, max_length=120)


class IncidentUpdate(BaseModel):
    status: Status | None = None
    severity: Severity | None = None
    assignee: str | None = Field(default=None, max_length=120)
    # Identity recorded against the timeline entries this update writes.
    actor: str = Field(default="system", max_length=120)


class IncidentRead(BaseModel):
    id: int
    reference: str
    title: str
    service: str
    severity: Severity
    status: Status
    assignee: str | None = None
    created_at: datetime
    mitigated_at: datetime | None = None
    resolved_at: datetime | None = None


class IncidentDetail(IncidentRead):
    description: str = ""
    timeline: list[TimelineEntryRead] = Field(default_factory=list)
