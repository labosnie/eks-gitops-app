from time import perf_counter

from fastapi import Depends, FastAPI, Request, Response, status
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Histogram,
    generate_latest,
)
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import settings
from app.database import check_database, get_session
from app.db_models import IncidentRecord
from app.models import Incident, IncidentCreate


HTTP_REQUESTS_TOTAL = Counter(
    "incident_api_http_requests_total",
    "Nombre total de requêtes HTTP reçues par incident-api.",
    ["method", "path", "status"],
)

HTTP_REQUEST_DURATION_SECONDS = Histogram(
    "incident_api_http_request_duration_seconds",
    "Durée des requêtes HTTP incident-api en secondes.",
    ["method", "path"],
)


app = FastAPI(
    title=settings.app_name,
    description="API de gestion d'incidents pour la plateforme GitOps Kubernetes",
    version="0.6.0",
)


@app.middleware("http")
async def prometheus_middleware(
    request: Request,
    call_next,
) -> Response:
    start_time = perf_counter()
    status_code = 500

    try:
        response = await call_next(request)
        status_code = response.status_code
        return response

    finally:
        route = request.scope.get("route")
        path = getattr(route, "path", request.url.path)

        if path != "/metrics":
            duration = perf_counter() - start_time

            HTTP_REQUESTS_TOTAL.labels(
                method=request.method,
                path=path,
                status=str(status_code),
            ).inc()

            HTTP_REQUEST_DURATION_SECONDS.labels(
                method=request.method,
                path=path,
            ).observe(duration)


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
            "checks": {
                "database": "error",
            },
        }

    return {
        "status": "ready",
        "checks": {
            "database": "ok",
        },
    }


@app.get(
    "/metrics",
    include_in_schema=False,
)
def metrics() -> Response:
    return Response(
        content=generate_latest(),
        headers={
            "Content-Type": CONTENT_TYPE_LATEST,
        },
    )


@app.get(
    "/incidents",
    response_model=list[Incident],
)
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
