"""Timeline request and response bodies."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.enums import EntryKind


class TimelineEntryCreate(BaseModel):
    author: str = Field(min_length=1, max_length=120)
    body: str = Field(min_length=1, max_length=4000)


class TimelineEntryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    kind: EntryKind
    author: str
    body: str
    created_at: datetime
