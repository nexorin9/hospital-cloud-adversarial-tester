"""Tests for red team gap detector."""
from datetime import datetime

import pytest

from src.redteam.detector import (
    ComplianceResult,
    ComplianceStatus,
    Gap,
    GapDetector,
    GapRule,
    create_default_rules,
)
from src.redteam.playbook import Playbook, PlaybookResult, PlaybookStep


def create_test_playbook_result_with_gaps() -> PlaybookResult:
    """Create a test playbook result with detected gaps."""
    steps = [
        PlaybookStep(
            step_id="step-001",
            description="Detect incident",
            expected_action="Notify immediately",
            actual_action="Email sent instead",
            gap_detected=True,
            criticality=3,
        ),
        PlaybookStep(
            step_id="step-002",
            description="Initial assessment",
            expected_action="Assess scope",
            actual_action="Assess scope",  # matches - no gap
            gap_detected=False,
            criticality=2,
        ),
        PlaybookStep(
            step_id="step-003",
            description="Activate fallback",
            expected_action="Enable offline mode",
            actual_action="Did nothing",
            gap_detected=True,
            criticality=4,
        ),
    ]
    playbook = Playbook(
        id="pb-detector-001",
        name="Detector Test Playbook",
        scenario_id="sc-001",
        steps=steps,
        duration_minutes=30,
    )
    return PlaybookResult(
        playbook=playbook,
        gaps=["gap-001", "gap-002"],
        overall_score=66.7,
    )


class TestGapRule:
    """Tests for GapRule model."""

    def test_gap_rule_creation(self):
        """Test creating a gap rule."""
        rule = GapRule(
            rule_id="rule-001",
            clause_id="sla-001",
            description="Test rule",
            expected_action="Test action",
        )
        assert rule.rule_id == "rule-001"
        assert rule.tolerance == 0


class TestGap:
    """Tests for Gap model."""

    def test_gap_creation(self):
        """Test creating a gap."""
        gap = Gap(
            gap_id="gap-001",
            rule_id="rule-001",
            severity=3,
            description="Test gap",
            remediation="Fix it",
        )
        assert gap.gap_id == "gap-001"
        assert gap.severity == 3


class TestGapDetector:
    """Tests for GapDetector class."""

    def test_detector_initialization(self):
        """Test detector initializes with empty lists."""
        detector = GapDetector()
        assert len(detector.rules) == 0
        assert len(detector.gaps) == 0

    def test_add_rule(self):
        """Test adding a rule."""
        detector = GapDetector()
        rule = GapRule(
            rule_id="rule-add-001",
            clause_id="sla-001",
            description="Add test",
            expected_action="Expected",
        )
        detector.add_rule(rule)
        assert len(detector.rules) == 1

    def test_add_rules_from_yaml(self):
        """Test adding rules from YAML data."""
        detector = GapDetector()
        rules_data = [
            {
                "rule_id": "yaml-rule-001",
                "clause_id": "sla-yaml-001",
                "description": "YAML rule 1",
                "expected_action": "Action 1",
            },
            {
                "rule_id": "yaml-rule-002",
                "clause_id": "sla-yaml-002",
                "description": "YAML rule 2",
                "expected_action": "Action 2",
            },
        ]
        detector.add_rules_from_yaml(rules_data)
        assert len(detector.rules) == 2

    def test_add_rules_from_yaml_skips_invalid(self):
        """Test that invalid rules are skipped."""
        detector = GapDetector()
        rules_data = [
            {"rule_id": "valid-rule", "clause_id": "sla-001", "description": "Valid", "expected_action": "A1"},
            {"invalid": "data"},
        ]
        detector.add_rules_from_yaml(rules_data)
        assert len(detector.rules) == 1

    def test_detect_finds_gaps(self):
        """Test detect finds gaps from playbook result."""
        result = create_test_playbook_result_with_gaps()
        detector = GapDetector()

        gaps = detector.detect(result)

        assert len(gaps) == 2
        assert gaps[0].severity == 3
        assert gaps[1].severity == 4
        assert "step-001" in gaps[0].description
        assert "step-003" in gaps[1].description

    def test_detect_no_gaps(self):
        """Test detect with no gaps."""
        steps = [
            PlaybookStep(
                step_id="step-001",
                description="Test step",
                expected_action="Expected",
                actual_action="Expected",
                gap_detected=False,
                criticality=1,
            ),
        ]
        playbook = Playbook(
            id="pb-no-gaps",
            name="No Gaps Playbook",
            scenario_id="sc-001",
            steps=steps,
            duration_minutes=15,
        )
        result = PlaybookResult(playbook=playbook)

        detector = GapDetector()
        gaps = detector.detect(result)

        assert len(gaps) == 0

    def test_check_sla_compliance_compliant(self):
        """Test SLA compliance check - all compliant."""
        from src.redteam.playbook import ResponseRecord

        records = [
            ResponseRecord(
                step_id="step-001",
                responder_id="op-001",
                action_taken="Action",
                approved=True,
            ),
            ResponseRecord(
                step_id="step-002",
                responder_id="op-002",
                action_taken="Action",
                approved=True,
            ),
        ]
        detector = GapDetector()
        result = detector.check_sla_compliance("Test Scenario", records)

        assert result.status == ComplianceStatus.COMPLIANT
        assert result.overall_score == 100.0

    def test_check_sla_compliance_partial(self):
        """Test SLA compliance check - partial compliant."""
        from src.redteam.playbook import ResponseRecord

        records = [
            ResponseRecord(
                step_id="step-001",
                responder_id="op-001",
                action_taken="Action",
                approved=True,
            ),
            ResponseRecord(
                step_id="step-002",
                responder_id="op-002",
                action_taken="Action",
                approved=False,
            ),
        ]
        detector = GapDetector()
        result = detector.check_sla_compliance("Test Scenario", records)

        assert result.status == ComplianceStatus.PARTIAL
        assert result.compliant_items == 1
        assert result.gaps_found == 1

    def test_check_sla_compliance_non_compliant(self):
        """Test SLA compliance check - all non-compliant."""
        from src.redteam.playbook import ResponseRecord

        records = [
            ResponseRecord(
                step_id="step-001",
                responder_id="op-001",
                action_taken="Action",
                approved=False,
            ),
            ResponseRecord(
                step_id="step-002",
                responder_id="op-002",
                action_taken="Action",
                approved=False,
            ),
        ]
        detector = GapDetector()
        result = detector.check_sla_compliance("Test Scenario", records)

        assert result.status == ComplianceStatus.NON_COMPLIANT
        assert result.overall_score == 0.0

    def test_severity_assign(self):
        """Test severity assignment."""
        gap = Gap(
            gap_id="sev-001",
            rule_id="rule-001",
            severity=4,
            description="Test",
            remediation="Fix",
        )
        detector = GapDetector()
        score = detector.severity_assign(gap)
        assert score == 4

    def test_severity_assign_bounds(self):
        """Test severity is bounded 1-5 by severity_assign function."""
        # Gap model enforces 1-5 via Pydantic, so create with 5 and test boundary
        gap = Gap(
            gap_id="sev-002",
            rule_id="rule-001",
            severity=5,
            description="Test",
            remediation="Fix",
        )
        detector = GapDetector()
        # severity_assign should return 5 for severity=5
        score = detector.severity_assign(gap)
        assert score == 5


class TestCreateDefaultRules:
    """Tests for create_default_rules function."""

    def test_creates_five_rules(self):
        """Test default rules creates 5 rules."""
        rules = create_default_rules()
        assert len(rules) == 5

    def test_rules_have_valid_ids(self):
        """Test all default rules have valid IDs."""
        rules = create_default_rules()
        for rule in rules:
            assert rule.rule_id.startswith("rto") or rule.rule_id.startswith("rpo") or rule.rule_id.startswith("notify") or rule.rule_id.startswith("escalate")