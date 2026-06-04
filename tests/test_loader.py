"""Tests for scenario loader and validator."""
import json
import tempfile
from pathlib import Path

import pytest
from pydantic import ValidationError

from src.scenario.card import ScenarioCard, FaultType
from src.scenario.loader import (
    load_scenario_from_file,
    load_scenarios_from_dir,
    validate_scenario,
    ScenarioCardLibrary,
)


class TestLoadScenarioFromFile:
    """Tests for load_scenario_from_file."""

    def test_load_valid_file(self, tmp_path: Path):
        """Test loading a valid scenario file."""
        data = {
            "id": "TEST_001",
            "name": "测试场景",
            "fault_type": "AccountSuspended",
            "duration_hours": 4.0,
            "events": [
                {
                    "timestamp": "2026-06-05T08:00:00",
                    "hour_offset": 0.0,
                    "event_type": "FaultInjected",
                    "description": "测试事件",
                    "expected_response": "测试响应",
                }
            ],
            "affected_modules": ["HIS_Outpatient"],
            "severity_weight": 8.0,
        }
        file_path = tmp_path / "test_scenario.json"
        file_path.write_text(json.dumps(data), encoding="utf-8")

        card = load_scenario_from_file(file_path)
        assert card.id == "TEST_001"
        assert card.name == "测试场景"
        assert card.fault_type == FaultType.ACCOUNT_SUSPENDED
        assert card.duration_hours == 4.0
        assert len(card.events) == 1

    def test_file_not_found(self, tmp_path: Path):
        """Test loading non-existent file raises FileNotFoundError."""
        with pytest.raises(FileNotFoundError):
            load_scenario_from_file(tmp_path / "nonexistent.json")

    def test_invalid_json_raises(self, tmp_path: Path):
        """Test loading invalid JSON raises ValueError."""
        file_path = tmp_path / "invalid.json"
        file_path.write_text("{ invalid json }", encoding="utf-8")

        with pytest.raises(ValueError):
            load_scenario_from_file(file_path)

    def test_invalid_data_raises(self, tmp_path: Path):
        """Test loading invalid scenario data raises ValidationError."""
        data = {
            "id": "TEST_001",
            "name": "测试场景",
            "fault_type": "AccountSuspended",
            "duration_hours": -1.0,  # invalid negative
            "events": [],
            "affected_modules": ["HIS"],
        }
        file_path = tmp_path / "invalid_scenario.json"
        file_path.write_text(json.dumps(data), encoding="utf-8")

        with pytest.raises(ValidationError):
            load_scenario_from_file(file_path)


class TestLoadScenariosFromDir:
    """Tests for load_scenarios_from_dir."""

    def test_load_all_from_dir(self, tmp_path: Path):
        """Test loading all scenario files from directory."""
        data1 = {
            "id": "TEST_001",
            "name": "场景1",
            "fault_type": "AccountSuspended",
            "duration_hours": 2.0,
            "events": [
                {
                    "timestamp": "2026-06-05T08:00:00",
                    "hour_offset": 0.0,
                    "event_type": "FaultInjected",
                    "description": "描述",
                    "expected_response": "响应",
                }
            ],
            "affected_modules": ["HIS"],
        }
        data2 = {
            "id": "TEST_002",
            "name": "场景2",
            "fault_type": "ServiceOutage",
            "duration_hours": 3.0,
            "events": [
                {
                    "timestamp": "2026-06-05T08:00:00",
                    "hour_offset": 0.0,
                    "event_type": "FaultInjected",
                    "description": "描述2",
                    "expected_response": "响应2",
                }
            ],
            "affected_modules": ["LIS"],
        }
        (tmp_path / "scenario1.json").write_text(json.dumps(data1), encoding="utf-8")
        (tmp_path / "scenario2.json").write_text(json.dumps(data2), encoding="utf-8")

        cards = load_scenarios_from_dir(tmp_path)
        assert len(cards) == 2
        ids = {c.id for c in cards}
        assert "TEST_001" in ids
        assert "TEST_002" in ids

    def test_directory_not_found(self, tmp_path: Path):
        """Test loading from non-existent directory raises NotADirectoryError."""
        with pytest.raises(NotADirectoryError):
            load_scenarios_from_dir(tmp_path / "nonexistent")

    def test_empty_directory(self, tmp_path: Path):
        """Test loading from empty directory returns empty list."""
        cards = load_scenarios_from_dir(tmp_path)
        assert len(cards) == 0

    def test_skips_invalid_files(self, tmp_path: Path):
        """Test that invalid JSON files are skipped."""
        valid_data = {
            "id": "TEST_001",
            "name": "有效场景",
            "fault_type": "ServiceOutage",
            "duration_hours": 2.0,
            "events": [
                {
                    "timestamp": "2026-06-05T08:00:00",
                    "hour_offset": 0.0,
                    "event_type": "Fault",
                    "description": "desc",
                    "expected_response": "resp",
                }
            ],
            "affected_modules": ["HIS"],
        }
        (tmp_path / "valid.json").write_text(json.dumps(valid_data), encoding="utf-8")
        (tmp_path / "invalid.json").write_text("not json", encoding="utf-8")

        cards = load_scenarios_from_dir(tmp_path)
        assert len(cards) == 1
        assert cards[0].id == "TEST_001"


class TestValidateScenario:
    """Tests for validate_scenario."""

    def test_validate_scenario_passes_for_valid_card(self):
        """Test validation passes for valid card."""
        card = ScenarioCard(
            id="TEST_001",
            name="测试",
            fault_type=FaultType.ACCOUNT_SUSPENDED,
            duration_hours=4.0,
            events=[
                {
                    "timestamp": "2026-06-05T08:00:00",
                    "hour_offset": 0.0,
                    "event_type": "Fault",
                    "description": "desc",
                    "expected_response": "resp",
                }
            ],
            affected_modules=["HIS"],
        )
        is_valid, errors = validate_scenario(card)
        assert is_valid is True
        assert len(errors) == 0

    def test_validate_scenario_returns_valid_for_json_parsed_card(self):
        """Test validate_scenario returns valid for card parsed from JSON."""
        json_str = """{
            "id": "TEST_001",
            "name": "测试",
            "fault_type": "AccountSuspended",
            "duration_hours": 4.0,
            "events": [
                {
                    "timestamp": "2026-06-05T08:00:00",
                    "hour_offset": 0.0,
                    "event_type": "Fault",
                    "description": "desc",
                    "expected_response": "resp"
                }
            ],
            "affected_modules": ["HIS"],
            "severity_weight": 8.0
        }"""
        card = ScenarioCard.model_validate_json(json_str)
        is_valid, errors = validate_scenario(card)
        assert is_valid is True
        assert len(errors) == 0


class TestScenarioCardLibrary:
    """Tests for ScenarioCardLibrary."""

    def test_add_and_get_card(self):
        """Test adding and retrieving cards."""
        library = ScenarioCardLibrary()
        card = ScenarioCard(
            id="TEST_001",
            name="测试",
            fault_type=FaultType.SERVICE_OUTAGE,
            duration_hours=2.0,
            events=[
                {
                    "timestamp": "2026-06-05T08:00:00",
                    "hour_offset": 0.0,
                    "event_type": "Fault",
                    "description": "desc",
                    "expected_response": "resp",
                }
            ],
            affected_modules=["LIS"],
        )
        library.add_card(card)
        retrieved = library.get_card("TEST_001")
        assert retrieved is not None
        assert retrieved.id == "TEST_001"

    def test_get_nonexistent_returns_none(self):
        """Test getting non-existent card returns None."""
        library = ScenarioCardLibrary()
        result = library.get_card("NONEXISTENT")
        assert result is None

    def test_get_by_fault_type(self):
        """Test filtering cards by fault type."""
        library = ScenarioCardLibrary()
        card1 = ScenarioCard(
            id="TEST_001",
            name="场景1",
            fault_type=FaultType.ACCOUNT_SUSPENDED,
            duration_hours=2.0,
            events=[
                {
                    "timestamp": "2026-06-05T08:00:00",
                    "hour_offset": 0.0,
                    "event_type": "Fault",
                    "description": "desc",
                    "expected_response": "resp",
                }
            ],
            affected_modules=["HIS"],
        )
        card2 = ScenarioCard(
            id="TEST_002",
            name="场景2",
            fault_type=FaultType.SERVICE_OUTAGE,
            duration_hours=3.0,
            events=[
                {
                    "timestamp": "2026-06-05T08:00:00",
                    "hour_offset": 0.0,
                    "event_type": "Fault",
                    "description": "desc",
                    "expected_response": "resp",
                }
            ],
            affected_modules=["LIS"],
        )
        library.add_card(card1)
        library.add_card(card2)

        suspended = library.get_by_fault_type(FaultType.ACCOUNT_SUSPENDED)
        assert len(suspended) == 1
        assert suspended[0].id == "TEST_001"

        outage = library.get_by_fault_type(FaultType.SERVICE_OUTAGE)
        assert len(outage) == 1
        assert outage[0].id == "TEST_002"

    def test_len(self):
        """Test library length."""
        library = ScenarioCardLibrary()
        card = ScenarioCard(
            id="TEST_001",
            name="测试",
            fault_type=FaultType.NETWORK_PARTITION,
            duration_hours=1.0,
            events=[
                {
                    "timestamp": "2026-06-05T08:00:00",
                    "hour_offset": 0.0,
                    "event_type": "Fault",
                    "description": "desc",
                    "expected_response": "resp",
                }
            ],
            affected_modules=["RIS"],
        )
        assert len(library) == 0
        library.add_card(card)
        assert len(library) == 1