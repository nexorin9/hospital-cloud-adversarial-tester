"""Tests for Scenario State Machine Engine."""
from datetime import datetime, timedelta

import pytest

from src.scenario.card import FaultType, ScenarioCard, TimelineEvent
from src.scenario.engine import ScenarioStateMachine


def create_sample_card() -> ScenarioCard:
    """Create a sample scenario card for testing."""
    events = [
        TimelineEvent(
            timestamp=datetime.now(),
            hour_offset=0.0,
            event_type="fault_occurred",
            description="Cloud account suspended",
            expected_response="Notify team, start incident response"
        ),
        TimelineEvent(
            timestamp=datetime.now() + timedelta(hours=1),
            hour_offset=1.0,
            event_type="service_degraded",
            description="HIS login failures increase",
            expected_response="Switch to backup authentication"
        ),
        TimelineEvent(
            timestamp=datetime.now() + timedelta(hours=2),
            hour_offset=2.0,
            event_type="outage",
            description="Patient registration unavailable",
            expected_response="Activate manual registration SOP"
        ),
        TimelineEvent(
            timestamp=datetime.now() + timedelta(hours=4),
            hour_offset=4.0,
            event_type="data_access_lost",
            description="Medical records inaccessible",
            expected_response="Use offline paper records"
        ),
    ]
    return ScenarioCard(
        id="test-scenario-001",
        name="Account Suspension Test",
        fault_type=FaultType.ACCOUNT_SUSPENDED,
        duration_hours=8.0,
        events=events,
        affected_modules=["HIS", "EMR", "Authentication"],
        severity_weight=2.0
    )


class TestScenarioStateMachine:
    """Tests for ScenarioStateMachine."""

    def test_initialization(self):
        """Test state machine initializes correctly."""
        card = create_sample_card()
        sm = ScenarioStateMachine(card)

        assert sm.current_hour == 0.0
        assert sm.state == "idle"
        assert len(sm.state_history) == 0

    def test_initial_state_snapshot(self):
        """Test initial state snapshot is recorded."""
        card = create_sample_card()
        sm = ScenarioStateMachine(card)

        state = sm.get_state()
        assert state.scenario_id == card.id
        assert state.current_hour == 0.0
        assert state.state == "idle"
        assert len(state.triggered_events) == 0
        assert len(state.pending_events) == 4

    def test_advance_first_event(self):
        """Test advancing to first event."""
        card = create_sample_card()
        sm = ScenarioStateMachine(card)

        event, reached_end = sm.advance()

        assert event is not None
        assert event.hour_offset == 0.0
        assert reached_end is False
        assert sm.state == "running"
        assert sm.current_hour == 0.0
        assert len(sm.state_history) == 2  # idle -> running, then running

    def test_advance_all_events(self):
        """Test advancing through all events."""
        card = create_sample_card()
        sm = ScenarioStateMachine(card)

        triggered = []
        while True:
            event, reached_end = sm.advance()
            if event:
                triggered.append(event)
            if reached_end:
                break

        assert len(triggered) == 4
        assert sm.state == "completed"
        assert sm.current_hour == 4.0

    def test_advance_after_completion(self):
        """Test that advance returns None after completion."""
        card = create_sample_card()
        sm = ScenarioStateMachine(card)

        # Run to completion
        while True:
            _, reached_end = sm.advance()
            if reached_end:
                break

        event, reached_end = sm.advance()
        assert event is None
        assert reached_end is True

    def test_inject_event(self):
        """Test injecting an additional event."""
        card = create_sample_card()
        sm = ScenarioStateMachine(card)

        injected = TimelineEvent(
            timestamp=datetime.now() + timedelta(hours=1, minutes=30),
            hour_offset=1.5,
            event_type="injected",
            description="Network partition detected",
            expected_response="Check network redundancy"
        )

        result = sm.inject_event(injected)
        assert result is True

        state = sm.get_state()
        assert state.branch_injected is True

    def test_inject_event_after_completion_fails(self):
        """Test injecting event after completion fails."""
        card = create_sample_card()
        sm = ScenarioStateMachine(card)

        # Run to completion
        while True:
            _, reached_end = sm.advance()
            if reached_end:
                break

        injected = TimelineEvent(
            timestamp=datetime.now(),
            hour_offset=1.0,
            event_type="late_injection",
            description="Should fail",
            expected_response=""
        )

        result = sm.inject_event(injected)
        assert result is False

    def test_reset(self):
        """Test reset functionality."""
        card = create_sample_card()
        sm = ScenarioStateMachine(card)

        # Advance a few steps
        sm.advance()
        sm.advance()
        assert sm.current_hour > 0

        sm.reset()

        assert sm.current_hour == 0.0
        assert sm.state == "idle"
        assert len(sm.state_history) == 0

    def test_get_state_snapshot(self):
        """Test state snapshot contains correct data."""
        card = create_sample_card()
        sm = ScenarioStateMachine(card)

        sm.advance()
        sm.advance()

        state = sm.get_state()
        assert state.scenario_id == card.id
        assert state.current_hour == 1.0
        assert len(state.triggered_events) == 2
        assert len(state.pending_events) == 2
        assert state.state == "running"

    def test_skip_to(self):
        """Test skipping to specific hour."""
        card = create_sample_card()
        sm = ScenarioStateMachine(card)

        triggered = sm.skip_to(2.0)

        assert len(triggered) == 3  # events at 0, 1, 2
        assert sm.current_hour == 2.0
        assert sm.state == "running"

    def test_skip_to_with_no_events(self):
        """Test skipping beyond all events."""
        card = create_sample_card()
        sm = ScenarioStateMachine(card)

        triggered = sm.skip_to(10.0)

        assert len(triggered) == 4
        assert sm.current_hour == 10.0

    def test_get_upcoming_events(self):
        """Test getting upcoming events."""
        card = create_sample_card()
        sm = ScenarioStateMachine(card)

        upcoming = sm.get_upcoming_events(2)
        assert len(upcoming) == 2
        assert upcoming[0].hour_offset == 0.0
        assert upcoming[1].hour_offset == 1.0

        sm.advance()
        upcoming = sm.get_upcoming_events(2)
        assert len(upcoming) == 2
        assert upcoming[0].hour_offset == 1.0
        assert upcoming[1].hour_offset == 2.0

    def test_get_upcoming_events_empty(self):
        """Test getting upcoming events when none left."""
        card = create_sample_card()
        sm = ScenarioStateMachine(card)

        # Skip past all events
        sm.skip_to(10.0)

        upcoming = sm.get_upcoming_events(5)
        assert len(upcoming) == 0

    def test_elapsed_hours(self):
        """Test elapsed hours calculation."""
        card = create_sample_card()
        sm = ScenarioStateMachine(card)

        assert sm.elapsed_hours() == 0.0

        sm.advance()
        sm.advance()
        assert sm.elapsed_hours() == 1.0

    def test_pause_resume(self):
        """Test pause and resume functionality."""
        card = create_sample_card()
        sm = ScenarioStateMachine(card)

        sm.advance()

        result = sm.pause()
        assert result is True
        assert sm.state == "paused"

        result = sm.resume()
        assert result is True
        assert sm.state == "running"

    def test_pause_when_not_running(self):
        """Test pause fails when not running."""
        card = create_sample_card()
        sm = ScenarioStateMachine(card)

        result = sm.pause()
        assert result is False

    def test_resume_when_not_paused(self):
        """Test resume fails when not paused."""
        card = create_sample_card()
        sm = ScenarioStateMachine(card)

        result = sm.resume()
        assert result is False

    def test_state_history_recorded(self):
        """Test that state history is recorded."""
        card = create_sample_card()
        sm = ScenarioStateMachine(card)

        sm.advance()
        initial_history_len = len(sm.state_history)

        sm.advance()
        assert len(sm.state_history) > initial_history_len

    def test_inject_event_processed_first(self):
        """Test that injected events are processed as separate branch (checked first on each advance)."""
        card = create_sample_card()
        sm = ScenarioStateMachine(card)

        # Inject an event at hour 1.5 (between existing 1.0 and 2.0)
        injected = TimelineEvent(
            timestamp=datetime.now() + timedelta(hours=1, minutes=30),
            hour_offset=1.5,
            event_type="injected",
            description="Injected at 1.5",
            expected_response=""
        )
        sm.inject_event(injected)

        # First advance should get injected (since checked first when idle)
        sm.advance()  # idle -> running, returns injected event
        assert sm.current_hour == 1.5

        # State shows both queues combined (injected first, then pending)
        state = sm.get_state()
        assert len(state.pending_events) == 4  # 1.0, 2.0, 4.0 + original 1.5 consumed
        assert state.branch_injected is True

    def test_get_state_with_empty_queue(self):
        """Test get_state when all events consumed."""
        card = create_sample_card()
        sm = ScenarioStateMachine(card)

        # Consume all events
        while True:
            _, reached_end = sm.advance()
            if reached_end:
                break

        state = sm.get_state()
        assert len(state.pending_events) == 0
        assert len(state.triggered_events) == 4