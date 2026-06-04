"""Tests for severity scoring engine."""

import pytest
from src.vuln.scoring import (
    RiskLevel,
    SeverityScore,
    SeverityScorer,
)


class TestSeverityScorer:
    """Test SeverityScorer class."""

    def setup_method(self):
        """Set up test fixtures."""
        self.scorer = SeverityScorer()

    def test_calculate_impact_score_basic(self):
        """Test basic impact score calculation."""
        gap = {"affected_modules": ["his", "emr"], "category": "ProcessMissing"}
        scenario_card = {"severity_weight": 1.0, "affected_modules": ["his", "emr"]}

        score = self.scorer.calculate_impact_score(gap, scenario_card)
        assert 0 <= score <= 100

    def test_calculate_impact_score_no_modules(self):
        """Test impact score with no affected modules."""
        gap = {"category": "ConfigError"}
        scenario_card = {"severity_weight": 1.0, "affected_modules": ["lis"]}

        score = self.scorer.calculate_impact_score(gap, scenario_card)
        assert 0 <= score <= 100

    def test_calculate_impact_score_high_weight_module(self):
        """Test impact score for high-weight modules like security."""
        gap = {"affected_modules": ["security", "infrastructure"], "category": "PermissionGap"}
        scenario_card = {"severity_weight": 1.5, "affected_modules": ["security", "infrastructure"]}

        score = self.scorer.calculate_impact_score(gap, scenario_card)
        assert score > 40  # Should be higher due to security module

    def test_calculate_duration_score(self):
        """Test duration score calculation."""
        gap = {}
        scenario_card = {"duration_hours": 24}

        score = self.scorer.calculate_duration_score(gap, scenario_card)
        assert 0 <= score <= 100

    def test_calculate_duration_score_short(self):
        """Test duration score for short outage."""
        gap = {}
        scenario_card = {"duration_hours": 1}

        score = self.scorer.calculate_duration_score(gap, scenario_card)
        assert score < 50  # Short outage should have lower score

    def test_calculate_duration_score_long(self):
        """Test duration score for long outage."""
        gap = {}
        scenario_card = {"duration_hours": 72}

        score = self.scorer.calculate_duration_score(gap, scenario_card)
        assert score > 50  # Long outage should have higher score

    def test_calculate_module_weight(self):
        """Test module weight retrieval."""
        weight = self.scorer.calculate_module_weight("his")
        assert weight == 1.5

    def test_calculate_module_weight_unknown(self):
        """Test module weight for unknown module."""
        weight = self.scorer.calculate_module_weight("unknown_module")
        assert weight == 1.0  # Should return default

    def test_calculate_final_score(self):
        """Test final score calculation."""
        gap = {"affected_modules": ["his"], "category": "ProcessMissing"}
        scenario_card = {"duration_hours": 8, "severity_weight": 1.0, "affected_modules": ["his"]}

        final_score, risk_level = self.scorer.calculate_final_score(gap, scenario_card)
        assert 0 <= final_score <= 100
        assert risk_level in [e.value for e in RiskLevel]

    def test_calculate_final_score_critical(self):
        """Test final score for critical risk."""
        gap = {"affected_modules": ["security", "infrastructure"], "category": "PermissionGap"}
        scenario_card = {"duration_hours": 48, "severity_weight": 2.0, "affected_modules": ["security", "infrastructure"]}

        final_score, risk_level = self.scorer.calculate_final_score(gap, scenario_card)
        assert final_score >= 50  # Should be high
        assert risk_level in [RiskLevel.HIGH.value, RiskLevel.CRITICAL.value]

    def test_score_gap_returns_severity_score(self):
        """Test score_gap returns SeverityScore model."""
        gap = {
            "gap_id": "gap-001",
            "affected_modules": ["his", "emr"],
            "category": "ProcessMissing",
        }
        scenario_card = {
            "duration_hours": 24,
            "severity_weight": 1.5,
            "affected_modules": ["his", "emr"],
        }

        result = self.scorer.score_gap(gap, scenario_card)
        assert isinstance(result, SeverityScore)
        assert result.gap_id == "gap-001"
        assert 0 <= result.impact_score <= 100
        assert 0 <= result.duration_score <= 100
        assert 0 <= result.module_weight <= 10
        assert 0 <= result.final_score <= 100
        assert result.risk_level in [e.value for e in RiskLevel]

    def test_score_gaps_multiple(self):
        """Test scoring multiple gaps."""
        gaps = [
            {"gap_id": "gap-001", "affected_modules": ["his"], "category": "ProcessMissing"},
            {"gap_id": "gap-002", "affected_modules": ["lis"], "category": "ConfigError"},
            {"gap_id": "gap-003", "affected_modules": ["security"], "category": "PermissionGap"},
        ]
        scenario_card = {
            "duration_hours": 12,
            "severity_weight": 1.0,
            "affected_modules": ["his", "lis", "security"],
        }

        results = self.scorer.score_gaps(gaps, scenario_card)
        assert len(results) == 3
        for result in results:
            assert isinstance(result, SeverityScore)
            assert result.gap_id.startswith("gap-")

    def test_risk_level_boundaries(self):
        """Test risk level classification boundaries."""
        # Test low risk
        scorer = SeverityScorer()
        gap = {"affected_modules": ["admin"], "category": "TimeoutSetting"}
        scenario_card = {"duration_hours": 0.5, "severity_weight": 0.5, "affected_modules": ["admin"]}

        score, level = scorer.calculate_final_score(gap, scenario_card)
        assert level == RiskLevel.LOW.value

        # Test critical risk
        gap_critical = {"affected_modules": ["security", "infrastructure"], "category": "PermissionGap"}
        scenario_card_critical = {"duration_hours": 72, "severity_weight": 2.0, "affected_modules": ["security", "infrastructure"]}

        score_critical, level_critical = scorer.calculate_final_score(gap_critical, scenario_card_critical)
        assert level_critical in [RiskLevel.HIGH.value, RiskLevel.CRITICAL.value]

    def test_custom_module_weights(self):
        """Test scorer with custom module weights."""
        custom_weights = {"his": 3.0, "emr": 2.5, "default": 1.0}
        scorer = SeverityScorer(module_weights=custom_weights)

        gap = {"affected_modules": ["his"], "category": "ProcessMissing"}
        scenario_card = {"severity_weight": 1.0, "affected_modules": ["his"]}

        score = scorer.calculate_impact_score(gap, scenario_card)
        assert score > 40  # Higher weight should increase score

    def test_empty_gap_list(self):
        """Test scoring empty gap list."""
        gaps = []
        scenario_card = {"duration_hours": 24, "severity_weight": 1.0, "affected_modules": ["his"]}

        results = self.scorer.score_gaps(gaps, scenario_card)
        assert len(results) == 0


class TestSeverityScore:
    """Test SeverityScore model."""

    def test_valid_severity_score(self):
        """Test creating valid SeverityScore."""
        score = SeverityScore(
            gap_id="gap-001",
            impact_score=75.5,
            duration_score=60.0,
            module_weight=1.5,
            final_score=68,
            risk_level=RiskLevel.HIGH,
        )
        assert score.gap_id == "gap-001"
        assert score.impact_score == 75.5
        assert score.final_score == 68
        assert score.risk_level == RiskLevel.HIGH.value

    def test_severity_score_validation(self):
        """Test SeverityScore field validation."""
        with pytest.raises(Exception):
            SeverityScore(
                gap_id="gap-001",
                impact_score=150,  # Should fail - > 100
                duration_score=60.0,
                module_weight=1.5,
                final_score=68,
                risk_level=RiskLevel.HIGH,
            )

    def test_severity_score_risk_level_enum(self):
        """Test risk level enum values."""
        score_low = SeverityScore(
            gap_id="gap-001",
            impact_score=20.0,
            duration_score=20.0,
            module_weight=1.0,
            final_score=15,
            risk_level=RiskLevel.LOW,
        )
        assert score_low.risk_level == "low"

        score_critical = SeverityScore(
            gap_id="gap-002",
            impact_score=90.0,
            duration_score=90.0,
            module_weight=1.8,
            final_score=95,
            risk_level=RiskLevel.CRITICAL,
        )
        assert score_critical.risk_level == "critical"