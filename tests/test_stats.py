from fastapi.testclient import TestClient

from tests.conftest import make_incident


def test_open_by_severity_includes_zero_counts(client: TestClient, services: dict) -> None:
    response = client.get("/stats/open-by-severity")

    assert response.status_code == 200
    assert response.json() == {"SEV1": 0, "SEV2": 0, "SEV3": 0, "SEV4": 0}


def test_open_by_severity_counts_only_open_incidents(client: TestClient, services: dict) -> None:
    make_incident(client, severity="SEV1")
    make_incident(client, severity="SEV2")
    make_incident(client, severity="SEV2")
    mitigated = make_incident(client, severity="SEV4")
    client.patch(f"/incidents/{mitigated['reference']}", json={"status": "mitigated"})

    response = client.get("/stats/open-by-severity")

    assert response.json() == {"SEV1": 1, "SEV2": 2, "SEV3": 0, "SEV4": 0}
