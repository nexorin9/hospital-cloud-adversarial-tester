"""Tests for red team playbook executor."""
import pytest

from src.redteam.executor import (
    ExecutionSummary,
    GapDetection,
    PlaybookExecutor,
)
from src.redteam.playbook import Playbook, PlaybookStep


def create_test_playbook() -> Playbook:
    """Create a test playbook for executor tests."""
    steps = [
        PlaybookStep(
            step_id="step-001",
            description="Detect account suspension",
            expected_action="Notify on-call immediately",
            criticality=3,
        ),
        PlaybookStep(
            step_id="step-002",
            description="Initial assessment",
            expected_action="Assess affected modules",
            criticality=2,
        ),
        PlaybookStep(
            step_id="step-003",
            description="Activate fallback",
            expected_action="Enable offline mode",
            criticality=4,
        ),
    ]
    return Playbook(
        id="pb-test-001",
        name="Test Playbook",
        scenario_id="sc-test-001",
        steps=steps,
        duration_minutes=30,
    )


class TestPlaybookExecutor:
    """Tests for PlaybookExecutor class."""

    def test_execute_step_matching_response(self):
        """Test execute step when response matches expected action."""
        playbook = create_test_playbook()
        executor = PlaybookExecutor(playbook)

        result = executor.execute_step("step-001", "Notify on-call immediately")

        assert result.gap_detected is False
        assert result.severity is None
        assert len(executor.response_records) == 1

    def test_execute_step_gap_detected(self):
        """Test execute step when response differs from expected."""
        playbook = create_test_playbook()
        executor = PlaybookExecutor(playbook)

        result = executor.execute_step("step-001", "Send email instead")

        assert result.gap_detected is True
        assert result.severity == 3
        assert "Expected:" in result.description
        assert "Got:" in result.description

    def test_execute_step_invalid_step_id(self):
        """Test executing with invalid step ID raises error."""
        playbook = create_test_playbook()
        executor = PlaybookExecutor(playbook)

        with pytest.raises(ValueError, match="not found"):
            executor.execute_step("invalid-step", "Some response")

    def test_get_current_step(self):
        """Test getting current step."""
        playbook = create_test_playbook()
        executor = PlaybookExecutor(playbook)

        current = executor.get_current_step()

        assert current.step_id == "step-001"

    def test_get_current_step_after_completion(self):
        """Test current step advances after execution."""
        playbook = create_test_playbook()
        executor = PlaybookExecutor(playbook)

        executor.execute_step("step-001", "Some response")
        current = executor.get_current_step()

        assert current.step_id == "step-002"

    def test_get_current_step_all_completed(self):
        """Test getting current step when all steps completed raises StopIteration."""
        playbook = create_test_playbook()
        executor = PlaybookExecutor(playbook)

        executor.execute_step("step-001", "Response 1")
        executor.execute_step("step-002", "Response 2")
        executor.execute_step("step-003", "Response 3")

        with pytest.raises(StopIteration):
            executor.get_current_step()

    def test_get_next_step(self):
        """Test getting next step without advancing."""
        playbook = create_test_playbook()
        executor = PlaybookExecutor(playbook)

        next_step = executor.get_next_step()

        assert next_step is not None
        assert next_step.step_id == "step-001"

    def test_get_next_step_after_execute(self):
        """Test next step is step-002 after executing step-001."""
        playbook = create_test_playbook()
        executor = PlaybookExecutor(playbook)

        executor.execute_step("step-001", "Response")
        next_step = executor.get_next_step()

        assert next_step.step_id == "step-002"

    def test_get_next_step_when_no_more_steps(self):
        """Test next step returns None when all steps done."""
        playbook = create_test_playbook()
        executor = PlaybookExecutor(playbook)

        executor.execute_step("step-001", "R1")
        executor.execute_step("step-002", "R2")
        executor.execute_step("step-003", "R3")
        next_step = executor.get_next_step()

        assert next_step is None

    def test_get_execution_summary(self):
        """Test getting execution summary."""
        playbook = create_test_playbook()
        executor = PlaybookExecutor(playbook)

        executor.execute_step("step-001", "Mismatch")  # gap
        executor.execute_step("step-002", "Assess affected modules")  # match

        summary = executor.get_execution_summary()

        assert summary.playbook_id == "pb-test-001"
        assert summary.total_steps == 3
        assert summary.completed_steps == 2
        assert summary.gaps_detected == 1
        assert summary.response_count == 2

    def test_get_execution_summary_all_match(self):
        """Test execution summary with all steps matching."""
        playbook = create_test_playbook()
        executor = PlaybookExecutor(playbook)

        executor.execute_step("step-001", "Notify on-call immediately")
        executor.execute_step("step-002", "Assess affected modules")

        summary = executor.get_execution_summary()

        assert summary.gaps_detected == 0
        assert summary.overall_score == 100.0

    def test_get_execution_summary_all_gap(self):
        """Test execution summary with all steps having gaps."""
        playbook = create_test_playbook()
        executor = PlaybookExecutor(playbook)

        executor.execute_step("step-001", "Wrong action")
        executor.execute_step("step-002", "Wrong action")
        executor.execute_step("step-003", "Wrong action")

        summary = executor.get_execution_summary()

        assert summary.gaps_detected == 3
        assert summary.overall_score == 0.0

    def test_rollback_to(self):
        """Test rolling back to a specific step."""
        playbook = create_test_playbook()
        executor = PlaybookExecutor(playbook)

        executor.execute_step("step-001", "Response 1")
        executor.execute_step("step-002", "Response 2")
        executor.execute_step("step-003", "Response 3")

        executor.rollback_to("step-001")

        assert executor.current_step_index == 1
        assert len(executor.response_records) == 1
        assert len(executor._step_results) == 1

    def test_rollback_to_invalid_step(self):
        """Test rolling back to invalid step raises error."""
        playbook = create_test_playbook()
        executor = PlaybookExecutor(playbook)

        with pytest.raises(ValueError, match="not found"):
            executor.rollback_to("invalid-step")

    def test_rollback_preserves_matching_records(self):
        """Test rollback keeps records up to the step."""
        playbook = create_test_playbook()
        executor = PlaybookExecutor(playbook)

        executor.execute_step("step-001", "Response 1")
        executor.execute_step("step-002", "Response 2")

        executor.rollback_to("step-001")

        assert len(executor.response_records) == 1
        assert executor.response_records[0].step_id == "step-001"

    def test_multiple_execution_same_step(self):
        """Test executing same step twice updates gap detection."""
        playbook = create_test_playbook()
        executor = PlaybookExecutor(playbook)

        executor.execute_step("step-001", "First response")
        executor.execute_step("step-001", "Second response")

        summary = executor.get_execution_summary()
        assert len(executor.response_records) == 2

    def test_executor_stores_response_records(self):
        """Test that response records are properly stored."""
        playbook = create_test_playbook()
        executor = PlaybookExecutor(playbook)

        executor.execute_step("step-001", "Action 1")
        executor.execute_step("step-002", "Action 2")

        assert len(executor.response_records) == 2
        assert executor.response_records[0].action_taken == "Action 1"
        assert executor.response_records[1].action_taken == "Action 2"