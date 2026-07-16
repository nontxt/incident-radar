"""A deployable unit that can experience incidents."""

from sqlmodel import Field, SQLModel


class Service(SQLModel, table=True):
    __tablename__ = "service"

    id: int | None = Field(default=None, primary_key=True)
    key: str = Field(index=True, unique=True, max_length=64)
    name: str
    owner_team: str
    # 1 is customer-facing and revenue-critical, 3 is internal only.
    tier: int = Field(default=3, ge=1, le=3)
    repo_url: str | None = Field(default=None)
