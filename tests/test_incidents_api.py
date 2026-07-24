import re

from fastapi.testclient import TestClient

from tests.conftest import make_incident

REFERENCE = re.compile(r"^IR-\d{4}-\d{4}$")


def test_create_generates_a_reference(client: TestClient, services: dict) -> None:
    first = make_incident(client, title="First")
    second = make_incident(client, title="Second")

    assert REFERENCE.match(first["reference"])
    assert REFERENCE.match(second["reference"])
    assert first["reference"] != second["reference"]
    assert first["status"] == "open"
    assert first["mitigated_at"] is None
    assert first["resolved_at"] is None


def test_create_against_unknown_service_returns_404(client: TestClient) -> None:
    response = client.post("/incidents", json={"title": "Nowhere", "service": "no-such-service"})

    assert response.status_code == 404


def test_list_returns_newest_first(client: TestClient, services: dict) -> None:
    make_incident(client, title="Older")
    make_incident(client, title="Newer")

    body = client.get("/incidents").json()

    assert [item["title"] for item in body] == ["Newer", "Older"]


def test_list_filters_by_service(client: TestClient, services: dict) -> None:
    make_incident(client, title="Checkout thing", service="checkout-api")
    make_incident(client, title="Billing thing", service="billing-worker")

    body = client.get("/incidents", params={"service": "billing-worker"}).json()

    assert [item["title"] for item in body] == ["Billing thing"]


def test_list_filters_by_status(client: TestClient, services: dict) -> None:
    make_incident(client, title="Still open")
    mitigated = make_incident(client, title="Mitigated one")
    client.patch(f"/incidents/{mitigated['reference']}", json={"status": "mitigated"})

    body = client.get("/incidents", params={"status": "mitigated"}).json()

    assert [item["title"] for item in body] == ["Mitigated one"]


def test_list_rejects_an_unknown_status(client: TestClient, services: dict) -> None:
    response = client.get("/incidents", params={"status": "on-fire"})

    assert response.status_code == 422


def test_detail_includes_the_timeline(client: TestClient, services: dict) -> None:
    incident = make_incident(client, title="With a note")
    client.post(
        f"/incidents/{incident['reference']}/timeline",
        json={"author": "marta.lindqvist", "body": "Looking at it."},
    )

    body = client.get(f"/incidents/{incident['reference']}").json()

    assert body["service"] == "checkout-api"
    assert [entry["body"] for entry in body["timeline"]] == ["Looking at it."]


def test_unknown_reference_returns_404(client: TestClient, services: dict) -> None:
    assert client.get("/incidents/IR-2026-9999").status_code == 404
    assert client.patch("/incidents/IR-2026-9999", json={"severity": "SEV1"}).status_code == 404
