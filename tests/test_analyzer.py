"""Tests for gap analyzer module."""
from datetime import datetime

import pytest

from src.redteam.detector import Gap
from src.vuln.analyzer import (
    GapAnalyzer,
    GapCategory,
    GapSummary,
)


def create_test_gaps() -> list[Gap]:
    """Create test gaps for analysis."""
    return [
        Gap(
            gap_id="gap-001",
            rule_id="rule-001",
            severity=4,
            description="Missing SOP for account suspension",
            remediation="制定标准化应急流程",
        ),
        Gap(
            gap_id="gap-002",
            rule_id="rule-002",
            severity=3,
            description="Insufficient backup capacity",
            remediation="增加资源扩容",
        ),
        Gap(
            gap_id="gap-003",
            rule_id="rule-003",
            severity=5,
            description="Permission denied for emergency access",
            remediation="调整权限配置",
        ),
        Gap(
            gap_id="gap-004",
            rule_id="rule-004",
            severity=2,
            description="Timeout value too short",
            remediation="增加超时阈值",
        ),
    ]


class TestGapAnalyzer:
    """Tests for GapAnalyzer class."""

    def test_analyzer_initialization(self):
        """Test analyzer initializes with empty gaps."""
        analyzer = GapAnalyzer()
        assert len(analyzer.gaps) == 0

    def test_analyzer_with_gaps(self):
        """Test analyzer initializes with provided gaps."""
        gaps = create_test_gaps()
        analyzer = GapAnalyzer(gaps)
        assert len(analyzer.gaps) == 4

    def test_add_gap(self):
        """Test adding a single gap."""
        analyzer = GapAnalyzer()
        gap = create_test_gaps()[0]
        analyzer.add_gap(gap)
        assert len(analyzer.gaps) == 1

    def test_add_gaps(self):
        """Test adding multiple gaps."""
        analyzer = GapAnalyzer()
        gaps = create_test_gaps()
        analyzer.add_gaps(gaps)
        assert len(analyzer.gaps) == 4

    def test_categorize_gap_process_missing(self):
        """Test categorizing process missing gap."""
        analyzer = GapAnalyzer()
        gap = Gap(
            gap_id="test-001",
            rule_id="rule-001",
            severity=3,
            description="Missing SOP for incident",
            remediation="制定 SOP",
        )
        category = analyzer.categorize_gap(gap)
        assert category == GapCategory.PROCESS_MISSING

    def test_categorize_gap_resource_insufficient(self):
        """Test categorizing resource insufficient gap."""
        analyzer = GapAnalyzer()
        gap = Gap(
            gap_id="test-002",
            rule_id="rule-002",
            severity=3,
            description="Insufficient resource capacity",
            remediation="扩容资源",
        )
        category = analyzer.categorize_gap(gap)
        assert category == GapCategory.RESOURCE_INSUFFICIENT

    def test_categorize_gap_permission_gap(self):
        """Test categorizing permission gap."""
        analyzer = GapAnalyzer()
        gap = Gap(
            gap_id="test-003",
            rule_id="rule-003",
            severity=4,
            description="Permission denied for operation",
            remediation="调整权限",
        )
        category = analyzer.categorize_gap(gap)
        assert category == GapCategory.PERMISSION_GAP

    def test_categorize_gap_timeout_setting(self):
        """Test categorizing timeout setting gap."""
        analyzer = GapAnalyzer()
        gap = Gap(
            gap_id="test-004",
            rule_id="rule-004",
            severity=2,
            description="Connection timeout too short",
            remediation="增加超时时间",
        )
        category = analyzer.categorize_gap(gap)
        assert category == GapCategory.TIMEOUT_SETTING

    def test_categorize_gap_config_error(self):
        """Test categorizing config error gap."""
        analyzer = GapAnalyzer()
        gap = Gap(
            gap_id="test-005",
            rule_id="rule-005",
            severity=3,
            description="Configuration error in settings",
            remediation="修正配置",
        )
        category = analyzer.categorize_gap(gap)
        assert category == GapCategory.CONFIG_ERROR

    def test_categorize_gap_default(self):
        """Test categorizing gap defaults to process missing."""
        analyzer = GapAnalyzer()
        gap = Gap(
            gap_id="test-006",
            rule_id="rule-006",
            severity=3,
            description="Some gap without clear category",
            remediation="General remediation",
        )
        category = analyzer.categorize_gap(gap)
        assert category == GapCategory.PROCESS_MISSING

    def test_root_cause_analysis(self):
        """Test root cause analysis."""
        analyzer = GapAnalyzer()
        gap = create_test_gaps()[0]
        root_cause = analyzer.root_cause_analysis(gap)
        assert "SOP" in root_cause or "流程" in root_cause

    def test_aggregate_gaps_by_category(self):
        """Test aggregating gaps by category."""
        gaps = create_test_gaps()
        analyzer = GapAnalyzer(gaps)
        aggregated = analyzer.aggregate_gaps_by_category()

        assert GapCategory.PROCESS_MISSING in aggregated
        assert GapCategory.RESOURCE_INSUFFICIENT in aggregated
        assert len(aggregated[GapCategory.PROCESS_MISSING]) >= 1

    def test_generate_gap_summary(self):
        """Test generating gap summary."""
        gaps = create_test_gaps()
        analyzer = GapAnalyzer(gaps)
        summary = analyzer.generate_gap_summary()

        assert summary.total_gaps == 4
        assert summary.average_severity == 3.5
        assert len(summary.critical_gaps) == 2  # severity >= 4
        assert len(summary.category_counts) == 5

    def test_generate_gap_summary_empty(self):
        """Test generating summary with no gaps."""
        analyzer = GapAnalyzer()
        summary = analyzer.generate_gap_summary()

        assert summary.total_gaps == 0
        assert summary.average_severity == 0.0
        assert len(summary.critical_gaps) == 0

    def test_generate_gap_summary_with_custom_gaps(self):
        """Test generating summary with custom gaps list."""
        gaps = create_test_gaps()[:2]
        analyzer = GapAnalyzer()
        summary = analyzer.generate_gap_summary(gaps)

        assert summary.total_gaps == 2
        assert len(summary.critical_gaps) == 1  # only gap-001 with severity 4

    def test_top_root_causes(self):
        """Test top root causes are identified."""
        gaps = create_test_gaps()
        analyzer = GapAnalyzer(gaps)
        summary = analyzer.generate_gap_summary()

        assert len(summary.top_root_causes) > 0


class TestGapSummary:
    """Tests for GapSummary dataclass."""

    def test_gap_summary_creation(self):
        """Test creating a gap summary."""
        summary = GapSummary(
            total_gaps=5,
            category_counts={GapCategory.PROCESS_MISSING: 3},
            critical_gaps=[],
            average_severity=3.0,
            top_root_causes=["Root cause 1"],
        )
        assert summary.total_gaps == 5
        assert summary.average_severity == 3.0