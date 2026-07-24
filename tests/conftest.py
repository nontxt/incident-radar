"""Test fixtures: a throwaway in-memory database and a client wired to it."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

from app import models  # noqa: F401  (import registers the tables)
from app.db import get_session
from app.main import app


@pytest.fixture(name="session")
def session_fixture() -> Iterator[Session]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    engine.dispose()


@pytest.fixture(name="client")
def client_fixture(session: Session) -> Iterator[TestClient]:
    app.dependency_overrides[get_session] = lambda: session
    # No lifespan: the fixture owns the schema, and running it would build a
    # database file next to the tests.
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture(name="services")
def services_fixture(client: TestClient) -> dict[str, dict]:
    """Two services, enough for the filter tests to have something to separate."""
    created = {}
    for spec in (
        {"key": "checkout-api", "name": "Checkout API", "owner_team": "Payments", "tier": 1},
        {"key": "billing-worker", "name": "Billing Worker", "owner_team": "Payments", "tier": 3},
    ):
        response = client.post("/services", json=spec)
        assert response.status_code == 201
        created[spec["key"]] = response.json()
    return created


def make_incident(client: TestClient, **overrides) -> dict:
    payload = {
        "title": "Something is slow",
        "description": "",
        "service": "checkout-api",
        "severity": "SEV3",
    }
    payload.update(overrides)
    response = client.post("/incidents", json=payload)
    assert response.status_code == 201, response.text
    return response.json()
