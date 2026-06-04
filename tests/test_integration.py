"""Tests for red team integration module."""
from datetime import datetime

import pytest

from src.redteam.detector import GapDetector
from src.redteam.executor import PlaybookExecutor
from src.redteam.integration import (
    DrillResult,
    DrillStatus,
    DrillStatusInfo,
    RedTeamIntegration,
)
from src.redteam.playbook import Playbook, PlaybookResult, PlaybookStep
from src.scenario.card import FaultType, ScenarioCard, TimelineEvent


def create_test_scenario_card() -> ScenarioCard:
    """Create a test scenario card."""
    events = [
        TimelineEvent(
            timestamp=datetime(2025, 1, 1, 10, 0, 0),
            hour_offset=0.0,
            event_type="incident_start",
            description="Account suspension detected",
            expected_response="Notify on-call immediately",
        ),
        TimelineEvent(
            timestamp=datetime(2025, 1, 1, 12, 0, 0),
            hour_offset=2.0,
            event_type="service_impact",
            description="HIS access degraded",
            expected_response="Activate fallback mode",
        ),
        TimelineEvent(
            timestamp=datetime(2025, 1, 1, 14, 0, 0),
            hour_offset=4.0,
            event_type="user_notification",
            description="Users notified of outage",
            expected_response="Send user notifications",
        ),
    ]
    return ScenarioCard(
        id="sc-integration-001",
        name="Account Suspension Test",
        fault_type=FaultType.ACCOUNT_SUSPENDED,
        duration_hours=8.0,
        events=events,
        affected_modules=["HIS", "PACS"],
        severity_weight=4,
    )


def create_test_playbook() -> Playbook:
    """Create a test playbook."""
    steps = [
        PlaybookStep(
            step_id="step-001",
            description="Detect incident",
            expected_action="Notify on-call",
            gap_detected=False,
            criticality=2,
        ),
        PlaybookStep(
            step_id="step-002",
            description="Assess impact",
            expected_action="Check affected modules",
            gap_detected=True,
            criticality=3,
        ),
    ]
    return Playbook(
        id="pb-integration-001",
        name="Integration Test Playbook",
        scenario_id="sc-integration-001",
        steps=steps,
        duration_minutes=30,
    )


class TestDrillResult:
    """Tests for DrillResult class."""

    def test_duration_minutes_with_end_time(self):
        """Test duration calculation with end time."""
        start = datetime(2025, 1, 1, 10, 0, 0)
        end = datetime(2025, 1, 1, 10, 30, 0)
        result = DrillResult(
            drill_id="d-001",
            scenario_name="Test",
            playbook_name="PB",
            gaps=[],
            compliance=None,
            start_time=start,
            end_time=end,
        )
        assert result.duration_minutes == 30.0

    def test_duration_minutes_without_end_time(self):
        """Test duration is 0 without end time."""
        result = DrillResult(
            drill_id="d-001",
            scenario_name="Test",
            playbook_name="PB",
            gaps=[],
            compliance=None,
            start_time=datetime.utcnow(),
        )
        assert result.duration_minutes == 0.0


class TestRedTeamIntegration:
    """Tests for RedTeamIntegration class."""

    def test_initialization(self):
        """Test integration initializes correctly."""
        from src.scenario.engine import ScenarioStateMachine

        card = create_test_scenario_card()
        engine = ScenarioStateMachine(card)
        playbook = create_test_playbook()
        executor = PlaybookExecutor(playbook)
        detector = GapDetector()

        integration = RedTeamIntegration(engine, executor, detector)

        assert integration.scenario_engine is engine
        assert integration.executor is executor
        assert integration.gap_detector is detector
        assert integration._status == DrillStatus.IDLE

    def test_run_drill_basic(self):
        """Test running a basic drill."""
        from src.scenario.engine import ScenarioStateMachine
        from src.redteam.detector import ComplianceStatus

        card = create_test_scenario_card()
        engine = ScenarioStateMachine(card)
        playbook = create_test_playbook()
        executor = PlaybookExecutor(playbook)
        detector = GapDetector()

        # Execute steps to generate gaps
        executor.execute_step("step-001", "Notify on-call")  # matches
        executor.execute_step("step-002", "Different response")  # gap

        integration = RedTeamIntegration(engine, executor, detector)

        result = integration.run_drill("sc-integration-001", "pb-integration-001")

        assert result.drill_id is not None
        assert result.scenario_name == "sc-integration-001"
        assert result.playbook_name == "pb-integration-001"
        assert result.gaps is not None
        assert integration._status == DrillStatus.COMPLETED

    def test_pause_drill(self):
        """Test pausing a drill."""
        from src.scenario.engine import ScenarioStateMachine

        card = create_test_scenario_card()
        engine = ScenarioStateMachine(card)
        playbook = create_test_playbook()
        executor = PlaybookExecutor(playbook)
        detector = GapDetector()

        integration = RedTeamIntegration(engine, executor, detector)
        integration._status = DrillStatus.RUNNING

        result = integration.pause_drill()

        assert result is True
        assert integration._status == DrillStatus.PAUSED

    def test_pause_drill_wrong_status(self):
        """Test pause fails when not running."""
        from src.scenario.engine import ScenarioStateMachine

        card = create_test_scenario_card()
        engine = ScenarioStateMachine(card)
        playbook = create_test_playbook()
        executor = PlaybookExecutor(playbook)
        detector = GapDetector()

        integration = RedTeamIntegration(engine, executor, detector)

        result = integration.pause_drill()

        assert result is False

    def test_resume_drill(self):
        """Test resuming a drill."""
        from src.scenario.engine import ScenarioStateMachine

        card = create_test_scenario_card()
        engine = ScenarioStateMachine(card)
        playbook = create_test_playbook()
        executor = PlaybookExecutor(playbook)
        detector = GapDetector()

        integration = RedTeamIntegration(engine, executor, detector)
        integration._status = DrillStatus.PAUSED

        result = integration.resume_drill()

        assert result is True
        assert integration._status == DrillStatus.RUNNING

    def test_resume_drill_wrong_status(self):
        """Test resume fails when not paused."""
        from src.scenario.engine import ScenarioStateMachine

        card = create_test_scenario_card()
        engine = ScenarioStateMachine(card)
        playbook = create_test_playbook()
        executor = PlaybookExecutor(playbook)
        detector = GapDetector()

        integration = RedTeamIntegration(engine, executor, detector)

        result = integration.resume_drill()

        assert result is False

    def test_get_drill_status(self):
        """Test getting drill status."""
        from src.scenario.engine import ScenarioStateMachine

        card = create_test_scenario_card()
        engine = ScenarioStateMachine(card)
        playbook = create_test_playbook()
        executor = PlaybookExecutor(playbook)
        detector = GapDetector()

        integration = RedTeamIntegration(engine, executor, detector)
        integration._status = DrillStatus.RUNNING
        integration._start_time = datetime.utcnow()

        status = integration.get_drill_status()

        assert status.status == DrillStatus.RUNNING
        assert status.gaps_found == 0
        assert status.responses_recorded == 0

    def test_auto_load_rules(self):
        """Test auto loading rules."""
        from src.scenario.engine import ScenarioStateMachine

        card = create_test_scenario_card()
        engine = ScenarioStateMachine(card)
        playbook = create_test_playbook()
        executor = PlaybookExecutor(playbook)
        detector = GapDetector()

        integration = RedTeamIntegration(engine, executor, detector)

        result = integration.auto_load_rules("sc-001")

        assert result is True
        assert len(integration.gap_detector.rules) == 5

    def test_get_drill_status_with_progress(self):
        """Test drill status shows progress."""
        from src.scenario.engine import ScenarioStateMachine

        card = create_test_scenario_card()
        engine = ScenarioStateMachine(card)
        playbook = create_test_playbook()
        executor = PlaybookExecutor(playbook)
        detector = GapDetector()

        integration = RedTeamIntegration(engine, executor, detector)
        integration._status = DrillStatus.RUNNING
        integration._start_time = datetime.utcnow()

        executor.execute_step("step-001", "Notify on-call")

        status = integration.get_drill_status()

        assert status.responses_recorded == 1
        assert status.progress_percent > 0