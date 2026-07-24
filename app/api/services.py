"""Service registry endpoints."""

from fastapi import APIRouter, status
from sqlmodel import col, select

from app.api.deps import SessionDep
from app.models.service import Service
from app.schemas.service import ServiceCreate, ServiceDetail, ServiceRead
from app.services_layer import Conflict
from app.services_layer.incident_service import open_count_for_service, require_service

router = APIRouter(prefix="/services", tags=["services"])


@router.get("", response_model=list[ServiceRead])
def list_services(session: SessionDep) -> list[Service]:
    return session.exec(select(Service).order_by(col(Service.key))).all()


@router.post("", response_model=ServiceRead, status_code=status.HTTP_201_CREATED)
def create_service(payload: ServiceCreate, session: SessionDep) -> Service:
    existing = session.exec(select(Service).where(Service.key == payload.key)).first()
    if existing is not None:
        raise Conflict(f"a service with key {payload.key!r} already exists")
    service = Service(**payload.model_dump())
    session.add(service)
    session.commit()
    session.refresh(service)
    return service


@router.get("/{key}", response_model=ServiceDetail)
def get_service(key: str, session: SessionDep) -> ServiceDetail:
    service = require_service(session, key)
    return ServiceDetail(
        **ServiceRead.model_validate(service).model_dump(),
        open_incident_count=open_count_for_service(session, service.id),
    )
