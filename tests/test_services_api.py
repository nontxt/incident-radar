from fastapi.testclient import TestClient

from tests.conftest import make_incident


def test_create_service(client: TestClient) -> None:
    response = client.post(
        "/services",
        json={
            "key": "search-indexer",
            "name": "Search Indexer",
            "owner_team": "Discovery",
            "tier": 2,
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["key"] == "search-indexer"
    assert body["tier"] == 2
    assert body["id"] > 0


def test_list_services_is_sorted_by_key(client: TestClient, services: dict) -> None:
    response = client.get("/services")

    assert response.status_code == 200
    assert [item["key"] for item in response.json()] == ["billing-worker", "checkout-api"]


def test_service_detail_counts_open_incidents(client: TestClient, services: dict) -> None:
    make_incident(client, title="Open one")
    resolved = make_incident(client, title="Will be resolved")
    client.patch(f"/incidents/{resolved['reference']}", json={"status": "mitigated"})
    client.patch(f"/incidents/{resolved['reference']}", json={"status": "resolved"})

    response = client.get("/services/checkout-api")

    assert response.status_code == 200
    assert response.json()["open_incident_count"] == 1


def test_duplicate_key_is_rejected(client: TestClient, services: dict) -> None:
    response = client.post(
        "/services",
        json={"key": "checkout-api", "name": "Duplicate", "owner_team": "Payments", "tier": 1},
    )

    assert response.status_code == 409
    assert "checkout-api" in response.json()["detail"]


def test_unknown_service_returns_404(client: TestClient) -> None:
    response = client.get("/services/does-not-exist")

    assert response.status_code == 404
