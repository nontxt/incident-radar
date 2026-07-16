"""A party that has asked to be told about incidents on a service."""

from sqlmodel import Field, SQLModel

from app.enums import Channel, Severity


class Subscriber(SQLModel, table=True):
    __tablename__ = "subscriber"

    id: int | None = Field(default=None, primary_key=True)
    service_id: int = Field(foreign_key="service.id", index=True)
    channel: Channel
    # An email address or a webhook URL, depending on the channel.
    target: str
    # The least severe level this subscriber wants to hear about.
    min_severity: Severity = Field(default=Severity.SEV2)
    # Shared secret used to sign webhook deliveries.
    secret: str | None = Field(default=None)
    active: bool = Field(default=True)
