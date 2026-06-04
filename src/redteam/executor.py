"""Red team playbook executor engine."""
from dataclasses import dataclass, field
from typing import Optional

from src.redteam.playbook import (
    Playbook,
    PlaybookResult,
    PlaybookStep,
    ResponseRecord,
)


@dataclass
class GapDetection:
    """Result of gap detection for a single step."""

    step_id: str
    gap_detected: bool
    severity: Optional[int] = None
    description: Optional[str] = None


@dataclass
class ExecutionSummary:
    """Summary of playbook execution."""

    playbook_id: str
    total_steps: int
    completed_steps: int
    gaps_detected: int
    overall_score: float
    response_count: int


class PlaybookExecutor:
    """Executes red team playbook steps and detects gaps."""

    def __init__(self, playbook: Playbook) -> None:
        """Initialize executor with a playbook.

        Args:
            playbook: The playbook to execute.
        """
        self.playbook = playbook
        self.current_step_index: int = 0
        self.response_records: list[ResponseRecord] = []
        self._step_results: dict[str, GapDetection] = {}

    def execute_step(self, step_id: str, response: str) -> GapDetection:
        """Execute a single step of the playbook.

        Args:
            step_id: ID of the step to execute.
            response: The actual response action taken.

        Returns:
            GapDetection result indicating whether a gap was detected.
        """
        step = self._find_step(step_id)
        if step is None:
            raise ValueError(f"Step {step_id} not found in playbook")

        gap_detected = step.expected_action != response
        gap_description = None
        severity = None

        if gap_detected:
            severity = step.criticality
            gap_description = (
                f"Expected: '{step.expected_action}', "
                f"Got: '{response}'"
            )

        detection = GapDetection(
            step_id=step_id,
            gap_detected=gap_detected,
            severity=severity,
            description=gap_description,
        )
        self._step_results[step_id] = detection

        record = ResponseRecord(
            step_id=step_id,
            responder_id="operator",
            action_taken=response,
        )
        self.response_records.append(record)

        self._move_to_next_step(step_id)
        return detection

    def get_current_step(self) -> PlaybookStep:
        """Get the current step.

        Returns:
            The current PlaybookStep.

        Raises:
            StopIteration: If all steps have been completed.
        """
        if self.current_step_index >= len(self.playbook.steps):
            raise StopIteration("All steps completed")
        return self.playbook.steps[self.current_step_index]

    def get_next_step(self) -> Optional[PlaybookStep]:
        """Get the next step without advancing.

        Returns:
            The next PlaybookStep, or None if no more steps.
        """
        next_index = self.current_step_index
        if next_index < len(self.playbook.steps):
            return self.playbook.steps[next_index]
        return None

    def get_execution_summary(self) -> ExecutionSummary:
        """Get an execution summary.

        Returns:
            ExecutionSummary with current execution statistics.
        """
        gaps_count = sum(
            1 for r in self._step_results.values() if r.gap_detected
        )
        total_steps = len(self.playbook.steps)
        completed = self.current_step_index

        score = 0.0
        if total_steps > 0:
            score = ((total_steps - gaps_count) / total_steps) * 100.0

        return ExecutionSummary(
            playbook_id=self.playbook.id,
            total_steps=total_steps,
            completed_steps=completed,
            gaps_detected=gaps_count,
            overall_score=score,
            response_count=len(self.response_records),
        )

    def rollback_to(self, step_id: str) -> None:
        """Rollback execution to a specific step.

        Args:
            step_id: Step ID to rollback to (exclusive - steps after this will be cleared).

        Raises:
            ValueError: If step_id is not found.
        """
        step_index = self._find_step_index(step_id)
        if step_index == -1:
            raise ValueError(f"Step {step_id} not found in playbook")

        # Set to step_index + 1 so next step to execute is the rolled-back step's next
        self.current_step_index = step_index + 1

        self.response_records = [
            r for r in self.response_records if r.step_id == step_id
        ]

        keys_to_remove = [
            k for k, v in self._step_results.items()
            if self._find_step_index(k) > step_index
        ]
        for k in keys_to_remove:
            del self._step_results[k]

    def _find_step(self, step_id: str) -> Optional[PlaybookStep]:
        """Find a step by ID."""
        for step in self.playbook.steps:
            if step.step_id == step_id:
                return step
        return None

    def _find_step_index(self, step_id: str) -> int:
        """Find step index by ID, returns -1 if not found."""
        for i, step in enumerate(self.playbook.steps):
            if step.step_id == step_id:
                return i
        return -1

    def _move_to_next_step(self, completed_step_id: str) -> None:
        """Move to next step after completing a step."""
        for i, step in enumerate(self.playbook.steps):
            if step.step_id == completed_step_id:
                if i >= self.current_step_index:
                    self.current_step_index = i + 1
                break