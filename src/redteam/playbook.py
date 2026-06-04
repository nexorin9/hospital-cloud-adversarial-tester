"""Red team playbook data models."""
from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class Criticality(str, Enum):
    """Criticality level for playbook steps."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class PlaybookStep(BaseModel):
    """A single step in a red team playbook."""

    step_id: str = Field(..., description="Unique step identifier")
    description: str = Field(..., description="Description of this step")
    expected_action: str = Field(..., description="Expected response action")
    actual_action: Optional[str] = Field(None, description="Actual action taken")
    gap_detected: bool = Field(False, description="Whether a gap was detected")
    criticality: int = Field(..., ge=1, le=5, description="Criticality level 1-5")

    @field_validator("criticality")
    @classmethod
    def validate_criticality(cls, v: int) -> int:
        if not 1 <= v <= 5:
            raise ValueError("criticality must be between 1 and 5")
        return v


class Playbook(BaseModel):
    """A red team playbook containing multiple steps."""

    id: str = Field(..., description="Playbook unique identifier")
    name: str = Field(..., description="Playbook name")
    scenario_id: str = Field(..., description="Associated scenario card ID")
    steps: list[PlaybookStep] = Field(..., min_length=1)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    duration_minutes: int = Field(..., gt=0)

    @field_validator("steps")
    @classmethod
    def validate_steps_not_empty(cls, v: list[PlaybookStep]) -> list[PlaybookStep]:
        if not v:
            raise ValueError("steps must not be empty")
        return v


class ResponseRecord(BaseModel):
    """A record of a response action taken during a drill."""

    step_id: str = Field(..., description="Associated step ID")
    responder_id: str = Field(..., description="ID of the responder")
    action_taken: str = Field(..., description="Description of action taken")
    at: datetime = Field(default_factory=datetime.utcnow)
    approved: bool = Field(False, description="Whether action was approved")


class PlaybookResult(BaseModel):
    """Result of a playbook execution."""

    playbook: Playbook
    response_records: list[ResponseRecord] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list, description="List of gap IDs detected")
    overall_score: float = Field(0.0, ge=0.0, le=100.0, description="Overall score 0-100")