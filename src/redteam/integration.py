"""Red team integration - connects scenario engine, executor, and gap detector."""
import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional

from src.redteam.detector import ComplianceResult, Gap, GapDetector
from src.redteam.executor import PlaybookExecutor
from src.redteam.playbook import PlaybookResult
from src.scenario.engine import ScenarioStateMachine


class DrillStatus(str, Enum):
    """Status of a drill execution."""

    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"


class DrillResult:
    """Result of a complete drill execution."""

    def __init__(
        self,
        drill_id: str,
        scenario_name: str,
        playbook_name: str,
        gaps: list[Gap],
        compliance: ComplianceResult,
        start_time: datetime,
        end_time: Optional[datetime] = None,
    ) -> None:
        self.drill_id = drill_id
        self.scenario_name = scenario_name
        self.playbook_name = playbook_name
        self.gaps = gaps
        self.compliance = compliance
        self.start_time = start_time
        self.end_time = end_time

    @property
    def duration_minutes(self) -> float:
        """Calculate duration in minutes."""
        if self.end_time is None:
            return 0.0
        delta = self.end_time - self.start_time
        return delta.total_seconds() / 60.0


@dataclass
class DrillStatusInfo:
    """Current status of a drill."""

    status: DrillStatus
    current_step: Optional[str] = None
    progress_percent: float = 0.0
    gaps_found: int = 0
    responses_recorded: int = 0
    elapsed_minutes: float = 0.0


class RedTeamIntegration:
    """Integrates scenario engine, executor, and gap detector."""

    def __init__(
        self,
        scenario_engine: ScenarioStateMachine,
        executor: PlaybookExecutor,
        gap_detector: GapDetector,
    ) -> None:
        """Initialize integration.

        Args:
            scenario_engine: The scenario state machine.
            executor: The playbook executor.
            gap_detector: The gap detector.
        """
        self.scenario_engine = scenario_engine
        self.executor = executor
        self.gap_detector = gap_detector
        self._drill_id: Optional[str] = None
        self._status = DrillStatus.IDLE
        self._start_time: Optional[datetime] = None
        self._paused_gap_detector_state: Optional[list[Gap]] = None

    def _build_playbook_result(self) -> PlaybookResult:
        """Build PlaybookResult from current executor state.

        Returns:
            PlaybookResult based on current executor state.
        """
        gaps = []
        for step_id, result in self.executor._step_results.items():
            if result.gap_detected:
                gaps.append(step_id)

        summary = self.executor.get_execution_summary()

        return PlaybookResult(
            playbook=self.executor.playbook,
            response_records=self.executor.response_records,
            gaps=gaps,
            overall_score=summary.overall_score,
        )

    def run_drill(self, scenario_id: str, playbook_id: str) -> DrillResult:
        """Run a complete end-to-end drill.

        Args:
            scenario_id: ID of the scenario card.
            playbook_id: ID of the playbook.

        Returns:
            DrillResult with gaps and compliance information.
        """
        self._drill_id = str(uuid.uuid4())
        self._status = DrillStatus.RUNNING
        self._start_time = datetime.utcnow()

        try:
            self.scenario_engine.reset()
            self.scenario_engine.advance()

            playbook_result = self._build_playbook_result()
            gaps = self.gap_detector.detect(playbook_result)

            compliance = self.gap_detector.check_sla_compliance(
                scenario_id,
                self.executor.response_records,
            )

            result = DrillResult(
                drill_id=self._drill_id,
                scenario_name=scenario_id,
                playbook_name=playbook_id,
                gaps=gaps,
                compliance=compliance,
                start_time=self._start_time,
                end_time=datetime.utcnow(),
            )

            self._status = DrillStatus.COMPLETED
            return result

        except Exception as e:
            self._status = DrillStatus.FAILED
            raise e

    def pause_drill(self) -> bool:
        """Pause the current drill.

        Returns:
            True if paused successfully.
        """
        if self._status != DrillStatus.RUNNING:
            return False

        self._status = DrillStatus.PAUSED
        self._paused_gap_detector_state = list(self.gap_detector.gaps)
        return True

    def resume_drill(self) -> bool:
        """Resume a paused drill.

        Returns:
            True if resumed successfully.
        """
        if self._status != DrillStatus.PAUSED:
            return False

        self._status = DrillStatus.RUNNING
        return True

    def get_drill_status(self) -> DrillStatusInfo:
        """Get current drill status.

        Returns:
            DrillStatusInfo with current status.
        """
        elapsed = 0.0
        if self._start_time:
            elapsed = (datetime.utcnow() - self._start_time).total_seconds() / 60.0

        progress = 0.0
        if self.executor.playbook and self.executor.current_step_index > 0:
            total = len(self.executor.playbook.steps)
            if total > 0:
                progress = (self.executor.current_step_index / total) * 100.0

        current_step = None
        try:
            current_step = self.executor.get_current_step().step_id
        except StopIteration:
            current_step = None

        return DrillStatusInfo(
            status=self._status,
            current_step=current_step,
            progress_percent=progress,
            gaps_found=len(self.gap_detector.gaps),
            responses_recorded=len(self.executor.response_records),
            elapsed_minutes=elapsed,
        )

    def auto_load_rules(self, scenario_card_id: str) -> bool:
        """Auto load rules based on scenario card type.

        Args:
            scenario_card_id: ID of the scenario card.

        Returns:
            True if rules were loaded successfully.
        """
        from src.redteam.detector import create_default_rules

        try:
            rules = create_default_rules()
            for rule in rules:
                self.gap_detector.add_rule(rule)
            return True
        except Exception:
            return False