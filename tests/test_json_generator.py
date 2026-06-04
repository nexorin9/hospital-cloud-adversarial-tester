"""Tests for JSON report generator."""
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List

import pytest

from src.report.json_generator import (
    DrillReportJSON,
    GapItem,
    JSONReportGenerator,
    RawEvent,
    RecommendationItem,
    ScoreCardData,
    SeverityColor,
)


class TestSeverityColor:
    """Test severity color mapping."""

    def test_info_level(self):
        assert SeverityColor.from_level(0) == SeverityColor.INFO
        assert SeverityColor.from_level(1) == SeverityColor.INFO

    def test_warn_level(self):
        assert SeverityColor.from_level(2) == SeverityColor.WARN

    def test_critical_level(self):
        assert SeverityColor.from_level(3) == SeverityColor.CRITICAL
        assert SeverityColor.from_level(4) == SeverityColor.CRITICAL
        assert SeverityColor.from_level(5) == SeverityColor.CRITICAL


class TestJSONReportGenerator:
    """Test JSON report generator."""

    def test_generate_report_basic(self):
        """Test basic report generation."""
        generator = JSONReportGenerator()
        drill_result: Dict[str, Any] = {
            "drill_id": "drill-001",
            "scenario": {
                "id": "scenario-001",
                "name": "账号冻结演练",
            },
            "start_time": datetime(2026, 1, 1, 10, 0, 0),
            "end_time": datetime(2026, 1, 1, 11, 30, 0),
            "duration_minutes": 90.0,
            "gaps": [
                {
                    "gap_id": "gap-001",
                    "rule_id": "rule-001",
                    "severity": 4,
                    "description": "未及时启动应急预案",
                    "remediation": "制定应急预案",
                    "category": "ProcessMissing",
                    "detected_at": "2026-01-01T10:30:00",
                },
            ],
            "recommendations": [
                {
                    "gap_id": "gap-001",
                    "category": "ProcessMissing",
                    "priority": "P1_HIGH",
                    "estimated_hours": 16.0,
                    "steps": [
                        {"description": "调研现有流程", "estimated_hours": 4.0},
                    ],
                    "owner": "医务部",
                },
            ],
            "raw_events": [
                {
                    "timestamp": "2026-01-01T10:00:00",
                    "hour_offset": 0,
                    "event_type": "AccountSuspended",
                    "description": "云账号被冻结",
                },
            ],
            "score_card": {
                "account_management": 75.0,
                "dependency_chain": 80.0,
                "degradation_sop": 60.0,
                "audit_chain": 90.0,
                "overall_score": 76.25,
            },
        }

        report = generator.generate_report(drill_result)

        assert report.drill_id == "drill-001"
        assert report.scenario_name == "账号冻结演练"
        assert report.scenario_id == "scenario-001"
        assert report.duration_minutes == 90.0
        assert report.total_gaps == 1
        assert report.critical_gaps == 1
        assert len(report.gaps) == 1
        assert report.gaps[0].gap_id == "gap-001"
        assert report.gaps[0].severity_color == "critical"
        assert report.score_card is not None
        assert report.score_card.overall_score == 76.25

    def test_generate_report_empty_gaps(self):
        """Test report generation with no gaps."""
        generator = JSONReportGenerator()
        drill_result: Dict[str, Any] = {
            "drill_id": "drill-002",
            "scenario": {"id": "scenario-002", "name": "无漏洞演练"},
            "start_time": datetime(2026, 1, 1, 10, 0, 0),
            "end_time": datetime(2026, 1, 1, 10, 30, 0),
            "duration_minutes": 30.0,
            "gaps": [],
            "recommendations": [],
            "raw_events": [],
        }

        report = generator.generate_report(drill_result)

        assert report.total_gaps == 0
        assert report.critical_gaps == 0
        assert len(report.gaps) == 0
        assert len(report.recommendations) == 0

    def test_generate_report_string_timestamps(self):
        """Test report generation with string timestamps."""
        generator = JSONReportGenerator()
        drill_result: Dict[str, Any] = {
            "drill_id": "drill-003",
            "scenario": {"id": "scenario-003", "name": "字符串时间戳"},
            "start_time": "2026-01-01T10:00:00",
            "end_time": "2026-01-01T11:00:00",
            "duration_minutes": 60.0,
            "gaps": [],
            "recommendations": [],
            "raw_events": [],
        }

        report = generator.generate_report(drill_result)

        assert report.start_time == "2026-01-01T10:00:00"
        assert report.end_time == "2026-01-01T11:00:00"

    def test_serialize_to_json(self):
        """Test JSON serialization."""
        generator = JSONReportGenerator()
        report = DrillReportJSON(
            drill_id="drill-test",
            scenario_name="测试演练",
            scenario_id="scenario-test",
            start_time="2026-01-01T10:00:00",
            end_time="2026-01-01T11:00:00",
            duration_minutes=60.0,
            gaps=[
                GapItem(
                    gap_id="gap-001",
                    rule_id="rule-001",
                    severity=3,
                    severity_color="critical",
                    description="测试缺口",
                    remediation="测试整改",
                    category="ProcessMissing",
                    detected_at="2026-01-01T10:30:00",
                ),
            ],
            recommendations=[
                RecommendationItem(
                    gap_id="gap-001",
                    category="ProcessMissing",
                    priority="P1_HIGH",
                    estimated_hours=16.0,
                    steps=[{"description": "测试步骤", "estimated_hours": 8.0}],
                    owner="信息科",
                ),
            ],
            score_card=ScoreCardData(
                account_management=80.0,
                dependency_chain=75.0,
                degradation_sop=70.0,
                audit_chain=85.0,
                overall_score=77.5,
            ),
            raw_events=[
                RawEvent(
                    timestamp="2026-01-01T10:00:00",
                    hour_offset=0,
                    event_type="ServiceOutage",
                    description="服务中断",
                ),
            ],
            total_gaps=1,
            critical_gaps=0,
        )

        json_str = generator.serialize_to_json(report)
        parsed = json.loads(json_str)

        assert parsed["drill_id"] == "drill-test"
        assert parsed["scenario_name"] == "测试演练"
        assert parsed["total_gaps"] == 1
        assert len(parsed["gaps"]) == 1
        assert parsed["gaps"][0]["severity_color"] == "critical"

    def test_save_to_file(self, tmp_path):
        """Test saving report to file."""
        generator = JSONReportGenerator(output_dir=tmp_path)
        report = DrillReportJSON(
            drill_id="drill-save",
            scenario_name="保存测试",
            scenario_id="scenario-save",
            start_time="2026-01-01T10:00:00",
            duration_minutes=30.0,
        )

        output_path = tmp_path / "report.json"
        result = generator.save_to_file(report, output_path)

        assert result is True
        assert output_path.exists()
        parsed = json.loads(output_path.read_text(encoding="utf-8"))
        assert parsed["drill_id"] == "drill-save"

    def test_save_to_file_creates_directory(self, tmp_path):
        """Test that save_to_file creates parent directories."""
        generator = JSONReportGenerator()
        report = DrillReportJSON(
            drill_id="drill-dir",
            scenario_name="目录测试",
            scenario_id="scenario-dir",
            start_time="2026-01-01T10:00:00",
            duration_minutes=15.0,
        )

        output_path = tmp_path / "subdir" / "report.json"
        result = generator.save_to_file(report, output_path)

        assert result is True
        assert output_path.exists()

    def test_save_to_file_with_real_path(self, tmp_path):
        """Test saving report to a real path."""
        generator = JSONReportGenerator()
        report = DrillReportJSON(
            drill_id="drill-real",
            scenario_name="真实路径测试",
            scenario_id="scenario-real",
            start_time="2026-01-01T10:00:00",
            duration_minutes=10.0,
        )

        output_path = tmp_path / "report.json"
        result = generator.save_to_file(report, output_path)

        assert result is True
        assert output_path.exists()
        parsed = json.loads(output_path.read_text(encoding="utf-8"))
        assert parsed["drill_id"] == "drill-real"