"""Incident endpoints."""

from fastapi import APIRouter, Query, status

from app.api.deps import SessionDep
from app.enums import Status
from app.schemas.incident import (
    IncidentCreate,
    IncidentDetail,
    IncidentRead,
    IncidentUpdate,
)
from app.schemas.timeline import TimelineEntryCreate, TimelineEntryRead
from app.services_layer import incident_service

router = APIRouter(prefix="/incidents", tags=["incidents"])


@router.get("", response_model=list[IncidentRead])
def list_incidents(
    session: SessionDep,
    service: str | None = Query(default=None, description="Filter by service key."),
    status_filter: Status | None = Query(
        default=None, alias="status", description="Filter by incident status."
    ),
) -> list[IncidentRead]:
    """Incidents matching the filters, most recently created first."""
    return incident_service.list_incidents(session, service=service, status=status_filter)


@router.post("", response_model=IncidentDetail, status_code=status.HTTP_201_CREATED)
def create_incident(payload: IncidentCreate, session: SessionDep) -> IncidentDetail:
    return incident_service.create_incident(session, payload)


@router.get("/{reference}", response_model=IncidentDetail)
def get_incident(reference: str, session: SessionDep) -> IncidentDetail:
    return incident_service.get_detail(session, reference)


@router.patch("/{reference}", response_model=IncidentDetail)
def update_incident(reference: str, payload: IncidentUpdate, session: SessionDep) -> IncidentDetail:
    return incident_service.update_incident(session, reference, payload)


@router.post(
    "/{reference}/timeline",
    response_model=TimelineEntryRead,
    status_code=status.HTTP_201_CREATED,
)
def append_note(
    reference: str, payload: TimelineEntryCreate, session: SessionDep
) -> TimelineEntryRead:
    return incident_service.add_note(session, reference, payload.author, payload.body)
