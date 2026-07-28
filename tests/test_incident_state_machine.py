from fastapi.testclient import TestClient

from tests.conftest import make_incident


def test_forward_transitions_stamp_their_timestamps(client: TestClient, services: dict) -> None:
    incident = make_incident(client)
    reference = incident["reference"]

    mitigated = client.patch(f"/incidents/{reference}", json={"status": "mitigated"}).json()
    assert mitigated["status"] == "mitigated"
    assert mitigated["mitigated_at"] is not None
    assert mitigated["resolved_at"] is None

    resolved = client.patch(f"/incidents/{reference}", json={"status": "resolved"}).json()
    assert resolved["status"] == "resolved"
    assert resolved["mitigated_at"] == mitigated["mitigated_at"]
    assert resolved["resolved_at"] is not None


def test_skipping_mitigated_is_rejected(client: TestClient, services: dict) -> None:
    incident = make_incident(client)

    response = client.patch(f"/incidents/{incident['reference']}", json={"status": "resolved"})

    assert response.status_code == 409
    assert "open" in response.json()["detail"]


def test_reopening_a_resolved_incident_returns_409(client: TestClient, services: dict) -> None:
    incident = make_incident(client)
    reference = incident["reference"]
    client.patch(f"/incidents/{reference}", json={"status": "mitigated"})
    client.patch(f"/incidents/{reference}", json={"status": "resolved"})

    response = client.patch(f"/incidents/{reference}", json={"status": "open"})

    assert response.status_code == 409
    assert "resolved" in response.json()["detail"]


def test_severity_changes_in_any_non_terminal_state(client: TestClient, services: dict) -> None:
    incident = make_incident(client, severity="SEV3")
    reference = incident["reference"]

    raised = client.patch(f"/incidents/{reference}", json={"severity": "SEV1"})
    assert raised.status_code == 200
    assert raised.json()["severity"] == "SEV1"

    client.patch(f"/incidents/{reference}", json={"status": "mitigated"})
    lowered = client.patch(f"/incidents/{reference}", json={"severity": "SEV3"})
    assert lowered.status_code == 200
    assert lowered.json()["severity"] == "SEV3"


def test_severity_cannot_change_once_resolved(client: TestClient, services: dict) -> None:
    incident = make_incident(client)
    reference = incident["reference"]
    client.patch(f"/incidents/{reference}", json={"status": "mitigated"})
    client.patch(f"/incidents/{reference}", json={"status": "resolved"})

    response = client.patch(f"/incidents/{reference}", json={"severity": "SEV1"})

    assert response.status_code == 409


def test_setting_the_same_status_is_a_no_op(client: TestClient, services: dict) -> None:
    incident = make_incident(client)

    response = client.patch(f"/incidents/{incident['reference']}", json={"status": "open"})

    assert response.status_code == 200
    assert response.json()["timeline"] == []
