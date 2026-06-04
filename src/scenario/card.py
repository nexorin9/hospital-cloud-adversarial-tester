"""Scenario Card Pydantic data models."""
from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


class FaultType(str, Enum):
    """Types of faults that can occur in hospital cloud scenarios."""
    ACCOUNT_SUSPENDED = "AccountSuspended"
    SERVICE_OUTAGE = "ServiceOutage"
    NETWORK_PARTITION = "NetworkPartition"
    CREDENTIAL_EXPIRY = "CredentialExpiry"


class TimelineEvent(BaseModel):
    """A single event in the scenario timeline."""
    timestamp: datetime
    hour_offset: float = Field(..., ge=0, description="Hours from scenario start")
    event_type: str
    description: str
    expected_response: str

    @field_validator("hour_offset")
    @classmethod
    def hour_offset_positive(cls, v: float) -> float:
        if v < 0:
            raise ValueError("hour_offset must be non-negative")
        return v


class ScenarioCard(BaseModel):
    """Complete scenario card model."""
    id: str
    name: str
    fault_type: FaultType
    duration_hours: float = Field(..., gt=0)
    events: List[TimelineEvent] = Field(..., min_length=1)
    affected_modules: List[str] = Field(..., min_length=1)
    severity_weight: float = Field(default=1.0, ge=0, le=10)

    @field_validator("duration_hours")
    @classmethod
    def duration_positive(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("duration_hours must be positive")
        return v

    @field_validator("events")
    @classmethod
    def events_not_empty(cls, v: List[TimelineEvent]) -> List[TimelineEvent]:
        if not v:
            raise ValueError("events cannot be empty")
        return v

    @field_validator("affected_modules")
    @classmethod
    def affected_modules_not_empty(cls, v: List[str]) -> List[str]:
        if not v:
            raise ValueError("affected_modules cannot be empty")
        return v