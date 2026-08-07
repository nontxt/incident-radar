"""Aggregate views over the incident store."""

from fastapi import APIRouter

from app.api.deps import SessionDep
from app.services_layer.incident_service import open_by_severity

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get("/open-by-severity", response_model=dict[str, int])
def open_incidents_by_severity(session: SessionDep) -> dict[str, int]:
    """Counts of open incidents grouped by severity, zero-count levels included."""
    return open_by_severity(session)
