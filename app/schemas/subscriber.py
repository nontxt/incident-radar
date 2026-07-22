"""Subscriber request and response bodies."""

from pydantic import BaseModel, Field

from app.enums import Channel, Severity


class SubscriberCreate(BaseModel):
    channel: Channel
    target: str = Field(min_length=3, max_length=500)
    min_severity: Severity = Severity.SEV2
    # Shared secret used to sign webhook deliveries. Write-only.
    secret: str | None = Field(default=None, max_length=200)
    active: bool = True


class SubscriberRead(BaseModel):
    """The stored ``secret`` is deliberately absent from responses."""

    id: int
    service: str
    channel: Channel
    target: str
    min_severity: Severity
    active: bool
