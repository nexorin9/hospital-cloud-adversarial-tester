"""Timeline progression and event scheduler for scenario cards."""
from datetime import datetime, timedelta
from typing import List, Optional, Tuple

from .card import ScenarioCard, TimelineEvent


class TimelineProgression:
    """Manages timeline progression with fixed-step tick advancement.

    tick_minutes: fixed step size (default 30 minutes)
    current_time: accumulated time as datetime
    events: list of TimelineEvent objects from the scenario card
    """

    def __init__(self, scenario_card: ScenarioCard, tick_minutes: int = 30):
        self.tick_minutes = tick_minutes
        self.scenario_card = scenario_card
        # sort events by hour_offset asc
        self._sorted: List[TimelineEvent] = sorted(
            scenario_card.events, key=lambda e: e.hour_offset
        )
        self._index = 0
        # current_time as elapsed hours from scenario start
        self._elapsed_hours = 0.0

    @property
    def current_time(self) -> datetime:
        """Current position in timeline as datetime."""
        return self.scenario_card.events[0].timestamp + timedelta(
            minutes=self.tick_minutes * self._index
        )

    def next_tick(self) -> Optional[Tuple[TimelineEvent, int]]:
        """Advance one tick and return next event and its index.

        Returns:
            Tuple of (event, index) or None if no more events.
        """
        if self._index >= len(self._sorted):
            return None
        event = self._sorted[self._index]
        self._index += 1
        # elapsed hours = tick_minutes * _index / 60.0
        self._elapsed_hours = self.tick_minutes * self._index / 60.0
        return event, self._index - 1

    def skip_to(self, hour_offset: float) -> List[Tuple[TimelineEvent, int]]:
        """Skip to a specific hour offset, returning all events passed.

        Returns:
            List of (event, index) that were in [current, target] range.
        """
        results = []
        while self._index < len(self._sorted):
            ev = self._sorted[self._index]
            if ev.hour_offset > hour_offset:
                break
            results.append((ev, self._index))
            self._index += 1
        self._elapsed_hours = hour_offset
        return results

    def get_upcoming_events(self, n: int) -> List[Tuple[TimelineEvent, int]]:
        """Return the next n events without advancing position."""
        results = []
        for i in range(self._index, min(self._index + n, len(self._sorted))):
            results.append((self._sorted[i], i))
        return results

    def elapsed_hours(self) -> float:
        """Return total elapsed hours in timeline progression."""
        return self._elapsed_hours

    def peek_next(self) -> Optional[Tuple[TimelineEvent, int]]:
        """Peek at the next event without advancing."""
        if self._index >= len(self._sorted):
            return None
        return self._sorted[self._index], self._index

    def reset(self) -> None:
        """Reset progression to initial state."""
        self._index = 0
        self._elapsed_hours = 0.0