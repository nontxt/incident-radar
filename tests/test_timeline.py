from fastapi.testclient import TestClient

from tests.conftest import make_incident


def test_notes_append_in_order(client: TestClient, services: dict) -> None:
    reference = make_incident(client)["reference"]

    for body in ("First look", "Second look"):
        response = client.post(
            f"/incidents/{reference}/timeline",
            json={"author": "priya.raghavan", "body": body},
        )
        assert response.status_code == 201
        assert response.json()["kind"] == "note"

    timeline = client.get(f"/incidents/{reference}").json()["timeline"]

    assert [entry["body"] for entry in timeline] == ["First look", "Second look"]


def test_status_change_writes_an_entry_with_both_values(client: TestClient, services: dict) -> None:
    reference = make_incident(client)["reference"]

    detail = client.patch(
        f"/incidents/{reference}", json={"status": "mitigated", "actor": "tomas.novak"}
    ).json()

    entry = detail["timeline"][-1]
    assert entry["kind"] == "status_change"
    assert entry["author"] == "tomas.novak"
    assert "open" in entry["body"]
    assert "mitigated" in entry["body"]


def test_severity_change_writes_an_entry_with_both_values(
    client: TestClient, services: dict
) -> None:
    reference = make_incident(client, severity="SEV3")["reference"]

    detail = client.patch(
        f"/incidents/{reference}", json={"severity": "SEV1", "actor": "system"}
    ).json()

    entry = detail["timeline"][-1]
    assert entry["kind"] == "severity_change"
    assert entry["author"] == "system"
    assert "SEV3" in entry["body"]
    assert "SEV1" in entry["body"]


def test_one_patch_can_write_several_entries(client: TestClient, services: dict) -> None:
    reference = make_incident(client, severity="SEV3")["reference"]

    detail = client.patch(
        f"/incidents/{reference}",
        json={"severity": "SEV2", "status": "mitigated", "assignee": "marta.lindqvist"},
    ).json()

    kinds = [entry["kind"] for entry in detail["timeline"]]
    assert kinds == ["severity_change", "status_change", "note"]
    assert detail["assignee"] == "marta.lindqvist"
