"""Tests for SLA mapper module."""
from datetime import datetime

import pytest
from pydantic import ValidationError

from src.redteam.detector import Gap
from src.vuln.sla_mapper import (
    ComplianceReport,
    ComplianceStatus,
    SLAMapper,
    SLAClause,
    create_default_clauses,
    DEFAULT_SLA_CLAUSES,
)


class TestSLAClause:
    """Tests for SLAClause model."""

    def test_create_clause_valid(self):
        """Test creating a valid SLA clause."""
        clause = SLAClause(
            clause_id="sla-test-001",
            category="测试类别",
            description="测试条款",
            requirement="测试要求",
            rto_hours=4.0,
            rpo_hours=0.25,
        )
        assert clause.clause_id == "sla-test-001"
        assert clause.rto_hours == 4.0
        assert clause.rpo_hours == 0.25

    def test_create_clause_without_hours(self):
        """Test creating clause without RTO/RPO hours."""
        clause = SLAClause(
            clause_id="sla-test-002",
            category="测试类别",
            description="测试条款",
            requirement="测试要求",
        )
        assert clause.rto_hours is None
        assert clause.rpo_hours is None

    def test_create_clause_with_optional_fields(self):
        """Test creating clause with optional fields."""
        clause = SLAClause(
            clause_id="sla-test-003",
            category="测试类别",
            description="测试条款",
            requirement="测试要求",
            rto_hours=None,
            rpo_hours=None,
        )
        assert clause.rto_hours is None
        assert clause.rpo_hours is None


class TestSLAMapper:
    """Tests for SLAMapper class."""

    def test_init_with_default_clauses(self):
        """Test initialization with default clauses."""
        mapper = SLAMapper()
        assert len(mapper.clauses) > 0

    def test_init_with_empty_list(self):
        """Test initialization with empty list."""
        mapper = SLAMapper([])
        assert len(mapper.clauses) == 0

    def test_add_clause(self):
        """Test adding a clause to mapper."""
        mapper = SLAMapper([])
        clause = SLAClause(
            clause_id="sla-new-001",
            category="测试",
            description="新条款",
            requirement="新要求",
            rto_hours=2.0,
        )
        mapper.add_clause(clause)
        assert len(mapper.clauses) == 1
        assert mapper._sla_map["sla-new-001"] == clause

    def test_add_clauses_from_yaml(self):
        """Test loading clauses from YAML data."""
        mapper = SLAMapper([])
        yaml_data = [
            {
                "clause_id": "sla-yaml-001",
                "category": "YAML测试",
                "description": "YAML条款",
                "requirement": "YAML要求",
                "rto_hours": 1.0,
            },
            {
                "clause_id": "sla-yaml-002",
                "category": "YAML测试",
                "description": "YAML条款2",
                "requirement": "YAML要求2",
            },
        ]
        mapper.add_clauses_from_yaml(yaml_data)
        assert len(mapper.clauses) == 2
        assert "sla-yaml-001" in mapper._sla_map

    def test_add_clauses_from_yaml_invalid(self):
        """Test loading clauses with invalid data skips silently."""
        mapper = SLAMapper([])
        yaml_data = [
            {"clause_id": "valid-001", "category": "测试", "description": "条款", "requirement": "要求"},
            {"invalid": "data"},
        ]
        mapper.add_clauses_from_yaml(yaml_data)
        assert len(mapper.clauses) == 1

    def test_map_gap_to_clause_rto(self):
        """Test mapping gap to RTO-related clause."""
        mapper = SLAMapper(create_default_clauses())
        gap = Gap(
            gap_id="gap-001",
            rule_id="rto-001",
            severity=4,
            description="RTO超出要求，系统恢复时间过长",
            remediation="需要优化恢复流程",
        )
        clause = mapper.map_gap_to_clause(gap)
        assert clause is not None
        assert clause.rto_hours is not None

    def test_map_gap_to_clause_rpo(self):
        """Test mapping gap to RPO-related clause."""
        mapper = SLAMapper(create_default_clauses())
        gap = Gap(
            gap_id="gap-002",
            rule_id="rpo-001",
            severity=3,
            description="数据备份丢失，RPO不达标",
            remediation="需要完善备份策略",
        )
        clause = mapper.map_gap_to_clause(gap)
        assert clause is not None
        assert clause.rpo_hours is not None

    def test_map_gap_to_clause_notify(self):
        """Test mapping gap to notification-related clause."""
        mapper = SLAMapper(create_default_clauses())
        gap = Gap(
            gap_id="gap-003",
            rule_id="notify-001",
            severity=3,
            description="通知延迟，未在要求时间内通知相关方",
            remediation="需要优化通知流程",
        )
        clause = mapper.map_gap_to_clause(gap)
        assert clause is not None

    def test_map_gap_to_clause_audit(self):
        """Test mapping gap to audit-related clause."""
        mapper = SLAMapper(create_default_clauses())
        gap = Gap(
            gap_id="gap-004",
            rule_id="audit-001",
            severity=3,
            description="审计日志缺失，关键操作未记录",
            remediation="需要完善审计日志",
        )
        clause = mapper.map_gap_to_clause(gap)
        assert clause is not None

    def test_map_gap_to_clause_no_match(self):
        """Test mapping gap with no matching clause returns default."""
        mapper = SLAMapper(create_default_clauses())
        gap = Gap(
            gap_id="gap-005",
            rule_id="unknown-001",
            severity=1,
            description="未知类型问题",
            remediation="需要人工评估",
        )
        clause = mapper.map_gap_to_clause(gap)
        # Should return first business continuity clause as default
        assert clause is not None

    def test_map_gap_to_clause_empty_clauses(self):
        """Test mapping gap with empty clauses returns None."""
        mapper = SLAMapper([])
        gap = Gap(
            gap_id="gap-006",
            rule_id="rto-001",
            severity=3,
            description="RTO超时",
            remediation="需要优化",
        )
        clause = mapper.map_gap_to_clause(gap)
        assert clause is None

    def test_check_compliance_gap_compliant(self):
        """Test compliance check with compliant gaps."""
        mapper = SLAMapper(create_default_clauses())
        gaps = [
            Gap(
                gap_id="gap-010",
                rule_id="rto-001",
                severity=2,  # Low severity = compliant
                description="RTO略长但可接受",
                remediation="继续监控",
            )
        ]
        report = mapper.check_compliance_gap("测试场景", gaps)
        assert report.status == ComplianceStatus.COMPLIANT
        assert report.compliant_items == 1
        assert report.non_compliant_items == 0
        assert report.overall_score == 100.0

    def test_check_compliance_gap_non_compliant(self):
        """Test compliance check with non-compliant gaps."""
        mapper = SLAMapper(create_default_clauses())
        gaps = [
            Gap(
                gap_id="gap-011",
                rule_id="rto-001",
                severity=4,  # High severity = non-compliant
                description="RTO严重超时",
                remediation="需要立即修复",
            )
        ]
        report = mapper.check_compliance_gap("测试场景", gaps)
        assert report.status == ComplianceStatus.NON_COMPLIANT
        assert report.compliant_items == 0
        assert report.non_compliant_items == 1
        assert report.overall_score == 0.0

    def test_check_compliance_gap_partial(self):
        """Test compliance check with mixed results."""
        mapper = SLAMapper(create_default_clauses())
        gaps = [
            Gap(
                gap_id="gap-012",
                rule_id="rto-001",
                severity=2,
                description="轻微问题",
                remediation="监控即可",
            ),
            Gap(
                gap_id="gap-013",
                rule_id="rto-002",
                severity=4,
                description="严重问题",
                remediation="需要立即处理",
            ),
        ]
        report = mapper.check_compliance_gap("测试场景", gaps)
        assert report.status == ComplianceStatus.PARTIAL
        assert report.compliant_items == 1
        assert report.non_compliant_items == 1
        assert report.overall_score == 50.0

    def test_check_compliance_gap_empty(self):
        """Test compliance check with empty gap list."""
        mapper = SLAMapper(create_default_clauses())
        report = mapper.check_compliance_gap("测试场景", [])
        assert report.total_gaps == 0
        assert report.overall_score == 100.0

    def test_check_compliance_gap_with_clause_details(self):
        """Test compliance check includes clause details."""
        mapper = SLAMapper(create_default_clauses())
        gaps = [
            Gap(
                gap_id="gap-014",
                rule_id="notify-001",
                severity=4,
                description="通知超时",
                remediation="优化通知流程",
            )
        ]
        report = mapper.check_compliance_gap("测试场景", gaps)
        assert len(report.details) > 0
        assert "gap-014" in report.details[0]

    def test_generate_compliance_summary(self):
        """Test generating compliance summary."""
        mapper = SLAMapper(create_default_clauses())
        gaps = [
            Gap(
                gap_id="gap-020",
                rule_id="rto-001",
                severity=2,
                description="轻微问题",
                remediation="监控",
            ),
            Gap(
                gap_id="gap-021",
                rule_id="rto-002",
                severity=4,
                description="严重问题",
                remediation="修复",
            ),
        ]
        summary = mapper.generate_compliance_summary(gaps)
        assert "总缺口数: 2" in summary
        assert "合规项目: 1" in summary
        assert "不合规项目: 1" in summary
        assert "合规得分: 50.0" in summary

    def test_generate_compliance_summary_empty(self):
        """Test generating summary with empty gaps."""
        mapper = SLAMapper(create_default_clauses())
        summary = mapper.generate_compliance_summary([])
        assert "无缺口数据" in summary

    def test_generate_compliance_summary_with_categories(self):
        """Test summary includes category breakdown."""
        mapper = SLAMapper(create_default_clauses())
        gaps = [
            Gap(
                gap_id="gap-030",
                rule_id="rto-001",
                severity=4,
                description="RTO超时",
                remediation="优化恢复",
            ),
            Gap(
                gap_id="gap-031",
                rule_id="notify-001",
                severity=3,
                description="通知延迟",
                remediation="优化通知",
            ),
        ]
        summary = mapper.generate_compliance_summary(gaps)
        assert "按类别统计:" in summary


class TestCreateDefaultClauses:
    """Tests for create_default_clauses function."""

    def test_returns_list(self):
        """Test that function returns a list."""
        clauses = create_default_clauses()
        assert isinstance(clauses, list)

    def test_returns_valid_clauses(self):
        """Test that all returned clauses are valid SLAClause objects."""
        clauses = create_default_clauses()
        for clause in clauses:
            assert isinstance(clause, SLAClause)
            assert clause.clause_id
            assert clause.category
            assert clause.description
            assert clause.requirement

    def test_has_business_continuity_clauses(self):
        """Test that clauses include business continuity category."""
        clauses = create_default_clauses()
        categories = {c.category for c in clauses}
        assert "业务连续性" in categories

    def test_has_notification_clauses(self):
        """Test that clauses include notification category."""
        clauses = create_default_clauses()
        categories = {c.category for c in clauses}
        assert "通知与升级" in categories

    def test_has_security_clauses(self):
        """Test that clauses include security audit category."""
        clauses = create_default_clauses()
        categories = {c.category for c in clauses}
        assert "安全审计" in categories


class TestComplianceReport:
    """Tests for ComplianceReport model."""

    def test_create_report(self):
        """Test creating a compliance report."""
        report = ComplianceReport(
            scenario_name="测试场景",
            status=ComplianceStatus.COMPLIANT,
            total_gaps=5,
            compliant_items=5,
            non_compliant_items=0,
            overall_score=100.0,
        )
        assert report.scenario_name == "测试场景"
        assert report.status == ComplianceStatus.COMPLIANT
        assert report.total_gaps == 5

    def test_report_with_details(self):
        """Test creating report with details."""
        report = ComplianceReport(
            scenario_name="测试场景",
            status=ComplianceStatus.PARTIAL,
            total_gaps=3,
            compliant_items=1,
            non_compliant_items=2,
            overall_score=33.3,
            details=["detail1", "detail2"],
        )
        assert len(report.details) == 2
        assert report.generated_at is not None