"""Subscriber endpoints, nested under a service."""

from fastapi import APIRouter, status

from app.api.deps import SessionDep
from app.schemas.subscriber import SubscriberCreate, SubscriberRead
from app.services_layer import subscriber_service

router = APIRouter(prefix="/services", tags=["subscribers"])


@router.get("/{key}/subscribers", response_model=list[SubscriberRead])
def list_subscribers(key: str, session: SessionDep) -> list[SubscriberRead]:
    return subscriber_service.list_subscribers(session, key)


@router.post(
    "/{key}/subscribers",
    response_model=SubscriberRead,
    status_code=status.HTTP_201_CREATED,
)
def create_subscriber(key: str, payload: SubscriberCreate, session: SessionDep) -> SubscriberRead:
    return subscriber_service.create_subscriber(session, key, payload)
