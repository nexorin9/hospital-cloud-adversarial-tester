"""Tests for timeline progression module."""
import pytest
from datetime import datetime, timedelta

from src.scenario.card import FaultType, ScenarioCard, TimelineEvent
from src.scenario.timeline import TimelineProgression


def _make_card_with_events(events: list) -> ScenarioCard:
    base = datetime(2024, 1, 1, 8, 0, 0)
    return ScenarioCard(
        id="test-scenario",
        name="Test Scenario",
        fault_type=FaultType.SERVICE_OUTAGE,
        duration_hours=4,
        events=events,
        affected_modules=["HIS", "EMR"],
        severity_weight=1.5,
    )


def _make_event(hour_offset: float, event_type: str = "service_down") -> TimelineEvent:
    return TimelineEvent(
        timestamp=datetime(2024, 1, 1, 8, 0, 0),
        hour_offset=hour_offset,
        event_type=event_type,
        description="Test event",
        expected_response="Respond immediately",
    )


class TestTimelineProgression:
    def test_init(self):
        card = _make_card_with_events([
            _make_event(0.0),
            _make_event(1.0),
            _make_event(2.0),
        ])
        tp = TimelineProgression(card, tick_minutes=30)
        assert tp.tick_minutes == 30
        assert tp.elapsed_hours() == 0.0

    def test_next_tick_returns_event_and_index(self):
        card = _make_card_with_events([
            _make_event(0.0),
            _make_event(1.0),
        ])
        tp = TimelineProgression(card)
        result = tp.next_tick()
        assert result is not None
        ev, idx = result
        assert ev.hour_offset == 0.0
        assert idx == 0
        assert tp.elapsed_hours() > 0.0

    def test_next_tick_returns_none_when_exhausted(self):
        card = _make_card_with_events([_make_event(0.0)])
        tp = TimelineProgression(card)
        tp.next_tick()
        assert tp.next_tick() is None

    def test_skip_to_returns_passed_events(self):
        card = _make_card_with_events([
            _make_event(0.0),
            _make_event(0.5),
            _make_event(1.0),
            _make_event(1.5),
        ])
        tp = TimelineProgression(card)
        results = tp.skip_to(1.0)
        assert len(results) == 3  # 0.0, 0.5, 1.0 passed
        # index should be at 1.5 event
        assert tp.elapsed_hours() == 1.0

    def test_skip_to_empty(self):
        card = _make_card_with_events([_make_event(2.0)])
        tp = TimelineProgression(card)
        results = tp.skip_to(0.0)
        assert len(results) == 0

    def test_get_upcoming_events(self):
        card = _make_card_with_events([
            _make_event(0.0),
            _make_event(1.0),
            _make_event(2.0),
        ])
        tp = TimelineProgression(card)
        upcoming = tp.get_upcoming_events(2)
        assert len(upcoming) == 2
        assert upcoming[0][0].hour_offset == 0.0
        assert upcoming[1][0].hour_offset == 1.0

    def test_get_upcoming_events_does_not_advance(self):
        card = _make_card_with_events([
            _make_event(0.0),
            _make_event(1.0),
        ])
        tp = TimelineProgression(card)
        tp.get_upcoming_events(2)
        assert tp.elapsed_hours() == 0.0

    def test_elapsed_hours(self):
        card = _make_card_with_events([_make_event(0.0), _make_event(3.0)])
        tp = TimelineProgression(card, tick_minutes=30)
        tp.next_tick()
        # after one tick (30 min), elapsed = 0.5 hours
        assert abs(tp.elapsed_hours() - 0.5) < 0.001

    def test_reset(self):
        card = _make_card_with_events([_make_event(0.0), _make_event(1.0)])
        tp = TimelineProgression(card)
        tp.next_tick()
        tp.next_tick()
        tp.reset()
        assert tp.elapsed_hours() == 0.0
        assert tp.peek_next() is not None
        assert tp.peek_next()[1] == 0

    def test_peek_next(self):
        card = _make_card_with_events([_make_event(0.0), _make_event(1.0)])
        tp = TimelineProgression(card)
        peek = tp.peek_next()
        assert peek is not None
        assert peek[0].hour_offset == 0.0
        assert tp.elapsed_hours() == 0.0  # peek should not advance

    def test_empty_card_after_skip(self):
        """Test behavior when all events skipped (not truly empty card due to validation)."""
        card = _make_card_with_events([_make_event(0.5)])
        tp = TimelineProgression(card)
        # skip past the only event
        results = tp.skip_to(1.0)
        assert len(results) == 1
        # now no more events
        assert tp.next_tick() is None
        assert tp.elapsed_hours() == 1.0

    def test_current_time_property(self):
        base = datetime(2024, 1, 1, 8, 0, 0)
        ev = TimelineEvent(
            timestamp=base,
            hour_offset=0.0,
            event_type="test",
            description="Test",
            expected_response="Respond",
        )
        card = _make_card_with_events([ev, _make_event(1.0)])
        tp = TimelineProgression(card, tick_minutes=30)
        # current_time should reflect position after some ticks
        tp.next_tick()
        # After 1 tick of 30 min from base, current_time = base + 30 min
        expected = base + timedelta(minutes=30)
        assert tp.current_time == expected