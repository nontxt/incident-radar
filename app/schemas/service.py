"""Service request and response bodies."""

from pydantic import BaseModel, ConfigDict, Field


class ServiceCreate(BaseModel):
    key: str = Field(min_length=2, max_length=64, pattern=r"^[a-z0-9][a-z0-9-]*$")
    name: str = Field(min_length=1, max_length=120)
    owner_team: str = Field(min_length=1, max_length=120)
    tier: int = Field(default=3, ge=1, le=3)
    repo_url: str | None = None


class ServiceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    key: str
    name: str
    owner_team: str
    tier: int
    repo_url: str | None = None


class ServiceDetail(ServiceRead):
    open_incident_count: int = 0
