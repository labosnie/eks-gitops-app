import os

os.environ["DATABASE_URL"] = "sqlite+pysqlite:///:memory:"

import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app


@pytest.fixture(autouse=True)
def reset_database() -> None:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


@pytest.fixture
def client() -> TestClient:
    with TestClient(app) as test_client:
        yield test_client


def test_health_check(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_readiness_check(client: TestClient) -> None:
    response = client.get("/ready")

    assert response.status_code == 200
    assert response.json()["status"] == "ready"
    assert response.json()["checks"]["database"] == "ok"


def test_incident_list_is_initially_empty(client: TestClient) -> None:
    response = client.get("/incidents")

    assert response.status_code == 200
    assert response.json() == []


def test_create_and_list_incident(client: TestClient) -> None:
    create_response = client.post(
        "/incidents",
        json={
            "title": "Pod en CrashLoopBackOff",
            "description": "Le conteneur redémarre continuellement.",
            "severity": "high",
        },
    )

    assert create_response.status_code == 201

    created_incident = create_response.json()

    assert created_incident["title"] == "Pod en CrashLoopBackOff"
    assert created_incident["severity"] == "high"
    assert created_incident["status"] == "open"
    assert "id" in created_incident
    assert "created_at" in created_incident
    assert "updated_at" in created_incident

    list_response = client.get("/incidents")

    assert list_response.status_code == 200
    assert len(list_response.json()) == 1
    assert list_response.json()[0]["id"] == created_incident["id"]


def test_reject_invalid_severity(client: TestClient) -> None:
    response = client.post(
        "/incidents",
        json={
            "title": "Incident invalide",
            "severity": "extreme",
        },
    )

    assert response.status_code == 422


def test_root_returns_application_configuration(
    client: TestClient,
) -> None:
    response = client.get("/")

    assert response.status_code == 200

    body = response.json()

    assert body["application"] == "incident-platform-api"
    assert body["environment"] == "development"
    assert body["log_level"] == "info"
    assert body["status"] == "running"


def test_metrics_endpoint(client: TestClient) -> None:
    client.get("/health")

    response = client.get("/metrics")

    assert response.status_code == 200
    assert "incident_api_http_requests_total" in response.text
    assert "incident_api_http_request_duration_seconds" in response.text
