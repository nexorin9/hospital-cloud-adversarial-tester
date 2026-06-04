"""Tests for Scenario Card models."""
import json
from datetime import datetime

import pytest
from pydantic import ValidationError

from src.scenario.card import (
    FaultType,
    ScenarioCard,
    TimelineEvent,
)


class TestTimelineEvent:
    """Tests for TimelineEvent model."""

    def test_valid_event(self):
        """Test creating a valid timeline event."""
        event = TimelineEvent(
            timestamp=datetime(2026, 6, 5, 8, 0, 0),
            hour_offset=0.0,
            event_type="FaultInjected",
            description="Test event",
            expected_response="Test response",
        )
        assert event.hour_offset == 0.0
        assert event.event_type == "FaultInjected"

    def test_negative_hour_offset_rejected(self):
        """Test that negative hour_offset is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            TimelineEvent(
                timestamp=datetime.now(),
                hour_offset=-1.0,
                event_type="Test",
                description="Test",
                expected_response="Test",
            )
        assert "greater_than_equal" in str(exc_info.value)


class TestScenarioCard:
    """Tests for ScenarioCard model."""

    def test_valid_scenario_card(self):
        """Test creating a valid scenario card."""
        event = TimelineEvent(
            timestamp=datetime(2026, 6, 5, 8, 0, 0),
            hour_offset=0.0,
            event_type="FaultInjected",
            description="Test event",
            expected_response="Test response",
        )
        card = ScenarioCard(
            id="TEST_001",
            name="Test Scenario",
            fault_type=FaultType.ACCOUNT_SUSPENDED,
            duration_hours=4.0,
            events=[event],
            affected_modules=["HIS_Outpatient"],
            severity_weight=8.0,
        )
        assert card.id == "TEST_001"
        assert card.fault_type == FaultType.ACCOUNT_SUSPENDED
        assert card.duration_hours == 4.0

    def test_zero_duration_rejected(self):
        """Test that zero duration is rejected."""
        event = TimelineEvent(
            timestamp=datetime.now(),
            hour_offset=0.0,
            event_type="Test",
            description="Test",
            expected_response="Test",
        )
        with pytest.raises(ValidationError) as exc_info:
            ScenarioCard(
                id="TEST_002",
                name="Test",
                fault_type=FaultType.SERVICE_OUTAGE,
                duration_hours=0.0,
                events=[event],
                affected_modules=["Test"],
            )
        assert "greater_than" in str(exc_info.value)

    def test_empty_events_rejected(self):
        """Test that empty events list is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            ScenarioCard(
                id="TEST_003",
                name="Test",
                fault_type=FaultType.SERVICE_OUTAGE,
                duration_hours=2.0,
                events=[],
                affected_modules=["Test"],
            )
        assert "too_short" in str(exc_info.value)

    def test_empty_affected_modules_rejected(self):
        """Test that empty affected_modules list is rejected."""
        event = TimelineEvent(
            timestamp=datetime.now(),
            hour_offset=0.0,
            event_type="Test",
            description="Test",
            expected_response="Test",
        )
        with pytest.raises(ValidationError) as exc_info:
            ScenarioCard(
                id="TEST_004",
                name="Test",
                fault_type=FaultType.SERVICE_OUTAGE,
                duration_hours=2.0,
                events=[event],
                affected_modules=[],
            )
        assert "too_short" in str(exc_info.value)

    def test_json_parsing(self):
        """Test parsing scenario card from JSON."""
        json_str = """{
            "id": "SCENARIO_001",
            "name": "云账号冻结",
            "fault_type": "AccountSuspended",
            "duration_hours": 4.0,
            "events": [
                {
                    "timestamp": "2026-06-05T08:00:00",
                    "hour_offset": 0.0,
                    "event_type": "FaultInjected",
                    "description": "账号冻结",
                    "expected_response": "联系厂商"
                }
            ],
            "affected_modules": ["HIS"],
            "severity_weight": 7.5
        }"""
        card = ScenarioCard.model_validate_json(json_str)
        assert card.id == "SCENARIO_001"
        assert card.fault_type == FaultType.ACCOUNT_SUSPENDED
        assert len(card.events) == 1

    def test_all_fault_types(self):
        """Test all fault types can be instantiated."""
        event = TimelineEvent(
            timestamp=datetime.now(),
            hour_offset=0.0,
            event_type="Test",
            description="Test",
            expected_response="Test",
        )
        for fault_type in FaultType:
            card = ScenarioCard(
                id=f"TEST_{fault_type}",
                name=f"Test {fault_type}",
                fault_type=fault_type,
                duration_hours=1.0,
                events=[event],
                affected_modules=["Test"],
            )
            assert card.fault_type == fault_type


class TestFaultType:
    """Tests for FaultType enum."""

    def test_all_types_exist(self):
        """Test all expected fault types exist."""
        assert FaultType.ACCOUNT_SUSPENDED.value == "AccountSuspended"
        assert FaultType.SERVICE_OUTAGE.value == "ServiceOutage"
        assert FaultType.NETWORK_PARTITION.value == "NetworkPartition"
        assert FaultType.CREDENTIAL_EXPIRY.value == "CredentialExpiry"