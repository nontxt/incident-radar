"""A period of degraded behaviour affecting one service."""

from datetime import datetime

from sqlmodel import Field, SQLModel

from app.db import utcnow
from app.enums import Severity, Status


class Incident(SQLModel, table=True):
    __tablename__ = "incident"

    id: int | None = Field(default=None, primary_key=True)
    # Human-facing identifier, format IR-YYYY-NNNN, assigned on create.
    reference: str = Field(index=True, unique=True, max_length=32)
    title: str
    description: str = ""
    service_id: int = Field(foreign_key="service.id", index=True)
    severity: Severity = Field(default=Severity.SEV3, index=True)
    status: Status = Field(default=Status.OPEN, index=True)
    assignee: str | None = Field(default=None)
    created_at: datetime = Field(default_factory=utcnow, index=True)
    mitigated_at: datetime | None = Field(default=None)
    resolved_at: datetime | None = Field(default=None)
