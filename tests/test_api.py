import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.store import incidents


client = TestClient(app)


@pytest.fixture(autouse=True)
def clear_incidents() -> None:
    incidents.clear()


def test_health_check() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_readiness_check() -> None:
    response = client.get("/ready")

    assert response.status_code == 200
    assert response.json()["status"] == "ready"
    assert response.json()["checks"]["memory_store"] == "ok"


def test_incident_list_is_initially_empty() -> None:
    response = client.get("/incidents")

    assert response.status_code == 200
    assert response.json() == []


def test_create_incident() -> None:
    response = client.post(
        "/incidents",
        json={
            "title": "Pod en CrashLoopBackOff",
            "description": "Le conteneur redémarre continuellement.",
            "severity": "high",
        },
    )

    assert response.status_code == 201

    body = response.json()

    assert body["title"] == "Pod en CrashLoopBackOff"
    assert body["severity"] == "high"
    assert body["status"] == "open"
    assert "id" in body
    assert "created_at" in body


def test_reject_invalid_severity() -> None:
    response = client.post(
        "/incidents",
        json={
            "title": "Incident invalide",
            "severity": "extreme",
        },
    )

    assert response.status_code == 422


def test_root_returns_application_configuration() -> None:
    response = client.get("/")

    assert response.status_code == 200

    body = response.json()

    assert body["application"] == "incident-platform-api"
    assert body["environment"] == "development"
    assert body["log_level"] == "info"
    assert body["status"] == "running"


def test_root_returns_application_configuration() -> None:
    response = client.get("/")

    assert response.status_code == 200

    body = response.json()

    assert body["application"] == "incident-platform-api"
    assert body["environment"] == "development"
    assert body["log_level"] == "info"
    assert body["status"] == "running"
