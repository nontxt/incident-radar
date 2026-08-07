from fastapi.testclient import TestClient

from tests.conftest import make_incident


def test_open_by_severity_counts_only_open_incidents(client: TestClient, services: dict) -> None:
    make_incident(client, severity="SEV1")
    make_incident(client, severity="SEV2")
    make_incident(client, severity="SEV2")
    mitigated = make_incident(client, severity="SEV4")
    client.patch(f"/incidents/{mitigated['reference']}", json={"status": "mitigated"})

    response = client.get("/stats/open-by-severity")

    assert response.json() == {"SEV1": 1, "SEV2": 2}
