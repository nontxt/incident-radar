"""Incident business rules: references, the state machine and timeline writes.

Nothing outside this module may change an incident's status or severity. The
timeline is the audit trail and it is only trustworthy if every change comes
through here.
"""

from sqlalchemy import func
from sqlmodel import Session, col, select

from app.db import utcnow
from app.enums import EntryKind, Severity, Status
from app.models.incident import Incident
from app.models.service import Service
from app.models.timeline import TimelineEntry
from app.schemas.incident import (
    IncidentCreate,
    IncidentDetail,
    IncidentRead,
    IncidentUpdate,
)
from app.schemas.timeline import TimelineEntryRead
from app.services_layer import Conflict, NotFound

# open -> mitigated -> resolved is the only forward path. resolved is terminal:
# an incident that recurs is filed as a new one and cross-referenced.
STATUS_FLOW: dict[Status, set[Status]] = {
    Status.OPEN: {Status.MITIGATED},
    Status.MITIGATED: {Status.RESOLVED},
    Status.RESOLVED: set(),
}


def require_service(session: Session, key: str) -> Service:
    service = session.exec(select(Service).where(Service.key == key)).first()
    if service is None:
        raise NotFound(f"no service with key {key!r}")
    return service


def next_reference(session: Session) -> str:
    """Allocate the next human-facing reference, format ``IR-YYYY-NNNN``."""
    prefix = f"IR-{utcnow().year}-"
    latest = session.exec(
        select(Incident.reference)
        .where(col(Incident.reference).startswith(prefix))
        .order_by(col(Incident.reference).desc())
    ).first()
    sequence = int(latest.rsplit("-", 1)[1]) + 1 if latest else 1
    return f"{prefix}{sequence:04d}"


def append_entry(
    session: Session,
    incident: Incident,
    kind: EntryKind,
    author: str,
    body: str,
) -> TimelineEntry:
    """Append to the timeline. Entries are never updated or deleted."""
    entry = TimelineEntry(
        incident_id=incident.id,
        kind=kind,
        author=author,
        body=body,
    )
    session.add(entry)
    return entry


def create_incident(session: Session, payload: IncidentCreate) -> IncidentDetail:
    service = require_service(session, payload.service)
    incident = Incident(
        reference=next_reference(session),
        title=payload.title,
        description=payload.description,
        service_id=service.id,
        severity=payload.severity,
        status=Status.OPEN,
        assignee=payload.assignee,
    )
    session.add(incident)
    session.commit()
    session.refresh(incident)
    return _detail(session, incident, service.key)


def list_incidents(
    session: Session,
    *,
    service: str | None = None,
    status: Status | None = None,
) -> list[IncidentRead]:
    """Incidents matching the filters, most recently created first."""
    statement = select(Incident, Service.key).join(
        Service, col(Service.id) == col(Incident.service_id)
    )
    if service is not None:
        statement = statement.where(Service.key == service)
    if status is not None:
        statement = statement.where(Incident.status == status)
    statement = statement.order_by(col(Incident.created_at).desc(), col(Incident.id).desc())
    return [_read(incident, key) for incident, key in session.exec(statement).all()]


def get_incident(session: Session, reference: str) -> tuple[Incident, str]:
    row = session.exec(
        select(Incident, Service.key)
        .join(Service, col(Service.id) == col(Incident.service_id))
        .where(Incident.reference == reference)
    ).first()
    if row is None:
        raise NotFound(f"no incident with reference {reference!r}")
    return row[0], row[1]


def get_detail(session: Session, reference: str) -> IncidentDetail:
    incident, service_key = get_incident(session, reference)
    return _detail(session, incident, service_key)


def update_incident(session: Session, reference: str, payload: IncidentUpdate) -> IncidentDetail:
    incident, service_key = get_incident(session, reference)
    actor = payload.actor

    if payload.severity is not None and payload.severity != incident.severity:
        _change_severity(session, incident, payload.severity, actor)
    if payload.status is not None and payload.status != incident.status:
        _change_status(session, incident, payload.status, actor)
    if payload.assignee is not None and payload.assignee != incident.assignee:
        previous = incident.assignee or "nobody"
        incident.assignee = payload.assignee
        append_entry(
            session,
            incident,
            EntryKind.NOTE,
            actor,
            f"Assignee changed from {previous} to {payload.assignee}",
        )

    session.add(incident)
    session.commit()
    session.refresh(incident)
    return _detail(session, incident, service_key)


def add_note(session: Session, reference: str, author: str, body: str) -> TimelineEntryRead:
    incident, _ = get_incident(session, reference)
    entry = append_entry(session, incident, EntryKind.NOTE, author, body)
    session.commit()
    session.refresh(entry)
    return TimelineEntryRead.model_validate(entry)


def timeline_for(session: Session, incident: Incident) -> list[TimelineEntryRead]:
    """Oldest first. The id breaks ties between entries written in the same tick."""
    entries = session.exec(
        select(TimelineEntry)
        .where(TimelineEntry.incident_id == incident.id)
        .order_by(col(TimelineEntry.created_at), col(TimelineEntry.id))
    ).all()
    return [TimelineEntryRead.model_validate(entry) for entry in entries]


def open_count_for_service(session: Session, service_id: int) -> int:
    return session.exec(
        select(func.count())
        .select_from(Incident)
        .where(Incident.service_id == service_id, Incident.status == Status.OPEN)
    ).one()


def open_by_severity(session: Session) -> dict[str, int]:
    """Counts of open incidents per severity, including the zeroes."""
    counts = {severity.value: 0 for severity in Severity}
    rows = session.exec(
        select(Incident.severity, func.count())
        .where(Incident.status == Status.OPEN)
        .group_by(col(Incident.severity))
    ).all()
    for severity, total in rows:
        counts[Severity(severity).value] = total
    return counts


def _change_severity(session: Session, incident: Incident, new: Severity, actor: str) -> None:
    if incident.status is Status.RESOLVED:
        raise Conflict("severity cannot be changed on a resolved incident")
    previous = incident.severity
    incident.severity = new
    append_entry(
        session,
        incident,
        EntryKind.SEVERITY_CHANGE,
        actor,
        f"Severity changed from {previous.value} to {new.value}",
    )


def _change_status(session: Session, incident: Incident, new: Status, actor: str) -> None:
    if new not in STATUS_FLOW[incident.status]:
        raise Conflict(f"cannot move an incident from {incident.status.value} to {new.value}")
    previous = incident.status
    incident.status = new
    stamped_at = utcnow()
    if new is Status.MITIGATED:
        incident.mitigated_at = stamped_at
    elif new is Status.RESOLVED:
        incident.resolved_at = stamped_at
    append_entry(
        session,
        incident,
        EntryKind.STATUS_CHANGE,
        actor,
        f"Status changed from {previous.value} to {new.value}",
    )


def _read(incident: Incident, service_key: str) -> IncidentRead:
    return IncidentRead(
        id=incident.id,
        reference=incident.reference,
        title=incident.title,
        service=service_key,
        severity=incident.severity,
        status=incident.status,
        assignee=incident.assignee,
        created_at=incident.created_at,
        mitigated_at=incident.mitigated_at,
        resolved_at=incident.resolved_at,
    )


def _detail(session: Session, incident: Incident, service_key: str) -> IncidentDetail:
    return IncidentDetail(
        **_read(incident, service_key).model_dump(),
        description=incident.description,
        timeline=timeline_for(session, incident),
    )
