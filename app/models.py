from datetime import datetime, timezone
from enum import StrEnum
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class Severity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class IncidentCreate(BaseModel):
    title: str = Field(min_length=3, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    severity: Severity


class Incident(IncidentCreate):
    id: UUID = Field(default_factory=uuid4)
    status: str = "open"
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
