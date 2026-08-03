from fastapi import FastAPI, status

from app.models import Incident, IncidentCreate
from app.store import incidents


app = FastAPI(
    title="Incident Platform API",
    description="API de gestion d'incidents pour la plateforme GitOps Kubernetes",
    version="0.1.0",
)


@app.get("/")
def read_root() -> dict[str, str]:
    return {
        "application": "incident-platform-api",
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
