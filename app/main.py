"""FastAPI application: settings, lifespan, router registration."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api import health, incidents, services, stats, subscribers
from app.config import settings
from app.db import create_db_and_tables
from app.services_layer import DomainError

logger = logging.getLogger("incident_radar")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    logging.basicConfig(level=settings.log_level)
    create_db_and_tables()
    logger.info("%s %s ready", settings.app_name, settings.version)
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.version,
    summary="Internal system of record for production incidents.",
    lifespan=lifespan,
)


@app.exception_handler(DomainError)
async def domain_error_handler(request: Request, exc: DomainError) -> JSONResponse:
    """Turn a rule violation from the service layer into an HTTP response."""
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


app.include_router(health.router)
app.include_router(services.router)
app.include_router(subscribers.router)
app.include_router(incidents.router)
app.include_router(stats.router)
