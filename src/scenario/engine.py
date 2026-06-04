"""Scenario State Machine Engine."""
from datetime import datetime, timedelta
from typing import Deque, List, Optional, Tuple
from collections import deque

from pydantic import BaseModel

from .card import ScenarioCard, TimelineEvent


class ScenarioState(BaseModel):
    """Current state of the scenario machine."""
    scenario_id: str
    current_hour: float
    current_time: datetime
    triggered_events: List[TimelineEvent]
    pending_events: List[TimelineEvent]
    state: str  # idle, running, paused, completed
    branch_injected: bool = False


class ScenarioStateMachine:
    """State machine that drives scenario events over timeline."""

    def __init__(self, scenario_card: ScenarioCard):
        self.card = scenario_card
        self._current_hour: float = 0.0
        self._events_queue: Deque[TimelineEvent] = deque(
            sorted(scenario_card.events, key=lambda e: e.hour_offset)
        )
        self._triggered_events: List[TimelineEvent] = []
        self._state_history: List[ScenarioState] = []
        self._state: str = "idle"
        self._injected_events: Deque[TimelineEvent] = deque()
        self._start_time: Optional[datetime] = None
        self._branch_injected: bool = False

    @property
    def current_hour(self) -> float:
        return self._current_hour

    @property
    def state(self) -> str:
        return self._state

    @property
    def state_history(self) -> List[ScenarioState]:
        return self._state_history

    def advance(self) -> Tuple[Optional[TimelineEvent], bool]:
        """Advance timeline to next event.

        Returns:
            Tuple of (next_event, reached_end)
                - next_event: The event that triggered, or None if none available
                - reached_end: True if timeline has completed
        """
        if self._state == "idle":
            self._start_time = datetime.now()
            self._state = "running"
            self._record_state_snapshot()

        # Check if there are injected events to process first
        if self._injected_events:
            event = self._injected_events.popleft()
            self._triggered_events.append(event)
            self._current_hour = event.hour_offset
            self._record_state_snapshot()
            return event, False

        # Get next event from queue
        if not self._events_queue:
            self._state = "completed"
            self._record_state_snapshot()
            return None, True

        # Find next event at or after current hour
        while self._events_queue:
            next_event = self._events_queue.popleft()
            if next_event.hour_offset >= self._current_hour:
                self._triggered_events.append(next_event)
                self._current_hour = next_event.hour_offset
                self._record_state_snapshot()
                return next_event, False

        # No more events
        self._state = "completed"
        self._record_state_snapshot()
        return None, True

    def inject_event(self, event: TimelineEvent) -> bool:
        """Inject an additional disruption event into the queue.

        Args:
            event: The event to inject

        Returns:
            True if injection successful
        """
        if self._state == "completed":
            return False

        # Mark that a branch was injected
        self._branch_injected = True
        # Insert in order of hour_offset into injected events
        inserted = False
        for i, existing in enumerate(self._injected_events):
            if event.hour_offset < existing.hour_offset:
                self._injected_events.insert(i, event)
                inserted = True
                break
        if not inserted:
            self._injected_events.append(event)
        return True

    def get_state(self) -> ScenarioState:
        """Return current state snapshot.

        Returns:
            ScenarioState with current status
        """
        current_time = (
            self._start_time.replace(hour=self._start_time.hour) + timedelta(hours=self._current_hour)
            if self._start_time else datetime.now()
        )
        return ScenarioState(
            scenario_id=self.card.id,
            current_hour=self._current_hour,
            current_time=current_time,
            triggered_events=list(self._triggered_events),
            pending_events=list(self._events_queue) + list(self._injected_events),
            state=self._state,
            branch_injected=self._branch_injected
        )

    def reset(self) -> None:
        """Reset state machine to initial state."""
        self._current_hour = 0.0
        self._events_queue = deque(
            sorted(self.card.events, key=lambda e: e.hour_offset)
        )
        self._triggered_events = []
        self._state_history = []
        self._state = "idle"
        self._injected_events = deque()
        self._start_time = None
        self._branch_injected = False

    def _record_state_snapshot(self) -> None:
        """Record a state snapshot to history."""
        self._state_history.append(self.get_state())

    def pause(self) -> bool:
        """Pause the scenario execution.

        Returns:
            True if paused successfully
        """
        if self._state == "running":
            self._state = "paused"
            self._record_state_snapshot()
            return True
        return False

    def resume(self) -> bool:
        """Resume a paused scenario.

        Returns:
            True if resumed successfully
        """
        if self._state == "paused":
            self._state = "running"
            self._record_state_snapshot()
            return True
        return False

    def skip_to(self, hour_offset: float) -> List[TimelineEvent]:
        """Skip to a specific hour offset, triggering all events along the way.

        Args:
            hour_offset: Target hour offset

        Returns:
            List of events that were triggered during skip
        """
        if self._state == "idle":
            self._start_time = datetime.now()
            self._state = "running"

        triggered = []
        while self._events_queue and self._events_queue[0].hour_offset <= hour_offset:
            event = self._events_queue.popleft()
            self._triggered_events.append(event)
            self._current_hour = event.hour_offset
            triggered.append(event)

        self._current_hour = hour_offset
        self._record_state_snapshot()
        return triggered

    def get_upcoming_events(self, n: int = 5) -> List[TimelineEvent]:
        """Get the next n upcoming events without triggering them.

        Args:
            n: Number of events to return

        Returns:
            List of upcoming events
        """
        upcoming = list(self._events_queue)[:n]
        return upcoming

    def elapsed_hours(self) -> float:
        """Get elapsed hours since scenario start.

        Returns:
            Elapsed hours
        """
        return self._current_hour