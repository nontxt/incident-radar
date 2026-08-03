"""Subscriber registration and selection."""

from sqlmodel import Session, col, select

from app.enums import Severity, is_at_least
from app.models.subscriber import Subscriber
from app.schemas.subscriber import SubscriberCreate, SubscriberRead
from app.services_layer.incident_service import require_service


def list_subscribers(session: Session, service_key: str) -> list[SubscriberRead]:
    service = require_service(session, service_key)
    rows = session.exec(
        select(Subscriber).where(Subscriber.service_id == service.id).order_by(col(Subscriber.id))
    ).all()
    return [_read(row, service.key) for row in rows]


def create_subscriber(
    session: Session, service_key: str, payload: SubscriberCreate
) -> SubscriberRead:
    service = require_service(session, service_key)
    subscriber = Subscriber(
        service_id=service.id,
        channel=payload.channel,
        target=payload.target,
        min_severity=payload.min_severity,
        secret=payload.secret,
        active=payload.active,
    )
    session.add(subscriber)
    session.commit()
    session.refresh(subscriber)
    return _read(subscriber, service.key)


def active_subscribers_for(
    session: Session, service_id: int, severity: Severity
) -> list[Subscriber]:
    """Active subscribers of a service whose ``min_severity`` is satisfied.

    A subscriber asking for SEV2 wants to hear about SEV1 as well, so the
    comparison is on rank rather than equality.
    """
    rows = session.exec(
        select(Subscriber)
        .where(Subscriber.service_id == service_id, Subscriber.active == True)  # noqa: E712
        .order_by(col(Subscriber.id))
    ).all()
    return [row for row in rows if is_at_least(severity, row.min_severity)]


def _read(subscriber: Subscriber, service_key: str) -> SubscriberRead:
    return SubscriberRead(
        id=subscriber.id,
        service=service_key,
        channel=subscriber.channel,
        target=subscriber.target,
        min_severity=subscriber.min_severity,
        active=subscriber.active,
    )
