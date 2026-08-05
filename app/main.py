from fastapi import FastAPI, status

from app.config import settings
from app.models import Incident, IncidentCreate
from app.store import incidents


app = FastAPI(
    title=settings.app_name,
    description="API de gestion d'incidents pour la plateforme GitOps Kubernetes",
    version="0.2.0",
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
def readiness_check() -> dict[str, object]:
    return {
        "status": "ready",
        "checks": {
            "memory_store": "ok",
        },
    }


@app.get("/incidents", response_model=list[Incident])
def list_incidents() -> list[Incident]:
    return incidents


@app.post(
    "/incidents",
    response_model=Incident,
    status_code=status.HTTP_201_CREATED,
)
def create_incident(payload: IncidentCreate) -> Incident:
    incident = Incident(**payload.model_dump())
    incidents.append(incident)
    return incident
