"""Append-only record attached to an incident."""

from datetime import datetime

from sqlmodel import Field, SQLModel

from app.db import utcnow
from app.enums import EntryKind


class TimelineEntry(SQLModel, table=True):
    __tablename__ = "timeline_entry"

    id: int | None = Field(default=None, primary_key=True)
    incident_id: int = Field(foreign_key="incident.id", index=True)
    kind: EntryKind = Field(default=EntryKind.NOTE)
    author: str
    body: str
    created_at: datetime = Field(default_factory=utcnow, index=True)
