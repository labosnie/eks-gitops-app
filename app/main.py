from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Response, status
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import settings
from app.database import Base, check_database, engine, get_session
from app.db_models import IncidentRecord
from app.models import Incident, IncidentCreate


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title=settings.app_name,
    description="API de gestion d'incidents pour la plateforme GitOps Kubernetes",
    version="0.3.0",
    lifespan=lifespan,
)


@app.get("/")
def read_root() -> dict[str, str]:
    return {
        "application": settings.app_name,
        "environment": settings.app_env,
        "log_level": settings.log_level,
        "status": "running",
    }


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "healthy"}


@app.get("/ready")
def readiness_check(response: Response) -> dict[str, object]:
    try:
        check_database()
    except SQLAlchemyError:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {
            "status": "not_ready",
            "checks": {"database": "error"},
        }

    return {
        "status": "ready",
        "checks": {"database": "ok"},
    }


@app.get("/incidents", response_model=list[Incident])
def list_incidents(
    session: Session = Depends(get_session),
) -> list[IncidentRecord]:
    statement = select(IncidentRecord).order_by(
        IncidentRecord.created_at.desc()
    )
    return list(session.scalars(statement))


@app.post(
    "/incidents",
    response_model=Incident,
    status_code=status.HTTP_201_CREATED,
)
def create_incident(
    payload: IncidentCreate,
    session: Session = Depends(get_session),
) -> IncidentRecord:
    incident = IncidentRecord(
        title=payload.title,
        description=payload.description,
        severity=payload.severity.value,
    )

    session.add(incident)
    session.commit()
    session.refresh(incident)

    return incident
