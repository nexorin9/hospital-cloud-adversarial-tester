"""Tests for red team playbook models."""
from datetime import datetime

import pytest
from pydantic import ValidationError

from src.redteam.playbook import (
    Criticality,
    Playbook,
    PlaybookResult,
    PlaybookStep,
    ResponseRecord,
)


class TestPlaybookStep:
    """Tests for PlaybookStep model."""

    def test_valid_step(self):
        """Test creating a valid playbook step."""
        step = PlaybookStep(
            step_id="step-001",
            description="Initial response to account suspension",
            expected_action="Notify team and escalate",
            criticality=3,
        )
        assert step.step_id == "step-001"
        assert step.gap_detected is False
        assert step.actual_action is None

    def test_optional_actual_action(self):
        """Test step with actual action provided."""
        step = PlaybookStep(
            step_id="step-002",
            description="Execute fallback procedure",
            expected_action="Activate offline mode",
            actual_action="Switched to paper-based workflow",
            gap_detected=True,
            criticality=4,
        )
        assert step.actual_action == "Switched to paper-based workflow"
        assert step.gap_detected is True

    def test_invalid_criticality_too_low(self):
        """Test that criticality below 1 raises error."""
        with pytest.raises(ValidationError):
            PlaybookStep(
                step_id="step-003",
                description="Test step",
                expected_action="Test action",
                criticality=0,
            )

    def test_invalid_criticality_too_high(self):
        """Test that criticality above 5 raises error."""
        with pytest.raises(ValidationError):
            PlaybookStep(
                step_id="step-004",
                description="Test step",
                expected_action="Test action",
                criticality=6,
            )

    def test_criticality_boundary_values(self):
        """Test criticality boundary values 1 and 5."""
        step1 = PlaybookStep(
            step_id="step-005",
            description="Minimal impact",
            expected_action="Log event",
            criticality=1,
        )
        assert step1.criticality == 1

        step5 = PlaybookStep(
            step_id="step-006",
            description="Maximal impact",
            expected_action="Emergency shutdown",
            criticality=5,
        )
        assert step5.criticality == 5


class TestPlaybook:
    """Tests for Playbook model."""

    def test_valid_playbook(self):
        """Test creating a valid playbook."""
        steps = [
            PlaybookStep(
                step_id="step-001",
                description="Detect incident",
                expected_action="Alert on-call",
                criticality=2,
            ),
            PlaybookStep(
                step_id="step-002",
                description="Initial assessment",
                expected_action="Assess scope",
                criticality=3,
            ),
        ]
        playbook = Playbook(
            id="pb-001",
            name="Account Suspension Response",
            scenario_id="sc-001",
            steps=steps,
            duration_minutes=60,
        )
        assert playbook.id == "pb-001"
        assert len(playbook.steps) == 2

    def test_empty_steps_rejected(self):
        """Test that empty steps list is rejected."""
        with pytest.raises(ValidationError):
            Playbook(
                id="pb-002",
                name="Empty Playbook",
                scenario_id="sc-001",
                steps=[],
                duration_minutes=30,
            )

    def test_playbook_with_custom_created_at(self):
        """Test playbook with custom created_at timestamp."""
        custom_time = datetime(2025, 1, 15, 10, 30, 0)
        steps = [
            PlaybookStep(
                step_id="step-001",
                description="Test",
                expected_action="Test",
                criticality=1,
            ),
        ]
        playbook = Playbook(
            id="pb-003",
            name="Custom Time Playbook",
            scenario_id="sc-001",
            steps=steps,
            created_at=custom_time,
            duration_minutes=45,
        )
        assert playbook.created_at == custom_time


class TestResponseRecord:
    """Tests for ResponseRecord model."""

    def test_valid_response_record(self):
        """Test creating a valid response record."""
        record = ResponseRecord(
            step_id="step-001",
            responder_id="operator-001",
            action_taken="Activated backup system",
        )
        assert record.approved is False
        assert record.at is not None

    def test_approved_response(self):
        """Test approved response record."""
        record = ResponseRecord(
            step_id="step-002",
            responder_id="operator-002",
            action_taken="Notified vendor support",
            approved=True,
        )
        assert record.approved is True


class TestPlaybookResult:
    """Tests for PlaybookResult model."""

    def test_playbook_result(self):
        """Test creating a playbook result."""
        steps = [
            PlaybookStep(
                step_id="step-001",
                description="Test step",
                expected_action="Test action",
                criticality=2,
            ),
        ]
        playbook = Playbook(
            id="pb-result-001",
            name="Result Test Playbook",
            scenario_id="sc-001",
            steps=steps,
            duration_minutes=30,
        )
        result = PlaybookResult(
            playbook=playbook,
            gaps=["gap-001", "gap-002"],
            overall_score=75.5,
        )
        assert len(result.gaps) == 2
        assert result.overall_score == 75.5
        assert len(result.response_records) == 0

    def test_result_empty_gaps(self):
        """Test result with no gaps detected."""
        steps = [
            PlaybookStep(
                step_id="step-001",
                description="Test step",
                expected_action="Test action",
                criticality=1,
            ),
        ]
        playbook = Playbook(
            id="pb-result-002",
            name="No Gaps Playbook",
            scenario_id="sc-001",
            steps=steps,
            duration_minutes=20,
        )
        result = PlaybookResult(
            playbook=playbook,
            overall_score=100.0,
        )
        assert len(result.gaps) == 0

    def test_result_score_boundaries(self):
        """Test result score boundaries."""
        steps = [
            PlaybookStep(
                step_id="step-001",
                description="Test",
                expected_action="Test",
                criticality=1,
            ),
        ]
        playbook = Playbook(
            id="pb-score-001",
            name="Score Test",
            scenario_id="sc-001",
            steps=steps,
            duration_minutes=15,
        )
        result_min = PlaybookResult(playbook=playbook, overall_score=0.0)
        assert result_min.overall_score == 0.0

        result_max = PlaybookResult(playbook=playbook, overall_score=100.0)
        assert result_max.overall_score == 100.0

    def test_result_with_response_records(self):
        """Test result with response records."""
        steps = [
            PlaybookStep(
                step_id="step-001",
                description="Test",
                expected_action="Test",
                criticality=1,
            ),
        ]
        playbook = Playbook(
            id="pb-records-001",
            name="Records Test",
            scenario_id="sc-001",
            steps=steps,
            duration_minutes=15,
        )
        records = [
            ResponseRecord(
                step_id="step-001",
                responder_id="op-001",
                action_taken="Action 1",
            ),
            ResponseRecord(
                step_id="step-001",
                responder_id="op-002",
                action_taken="Action 2",
            ),
        ]
        result = PlaybookResult(
            playbook=playbook,
            response_records=records,
            overall_score=85.0,
        )
        assert len(result.response_records) == 2