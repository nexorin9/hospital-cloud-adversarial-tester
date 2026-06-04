"""Tests for HTML report generator."""
from datetime import datetime
from pathlib import Path
from typing import Any, Dict

import pytest

from src.report.html_generator import HTMLReportGenerator


class TestHTMLReportGenerator:
    """Test HTML report generator."""

    def test_generate_report_basic(self):
        """Test basic HTML report generation."""
        generator = HTMLReportGenerator()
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

        html = generator.generate_report(drill_result)

        assert "账号冻结演练" in html
        assert "drill-001" in html
        assert "gap-001" in html
        assert "ProcessMissing" in html
        assert "严重" in html or "critical" in html
        assert "90" in html

    def test_generate_report_empty_gaps(self):
        """Test HTML generation with no gaps."""
        generator = HTMLReportGenerator()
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

        html = generator.generate_report(drill_result)

        assert "无漏洞演练" in html
        assert "未发现漏洞" in html or "empty-message" in html

    def test_generate_report_string_timestamps(self):
        """Test HTML generation with string timestamps."""
        generator = HTMLReportGenerator()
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

        html = generator.generate_report(drill_result)

        assert "字符串时间戳" in html
        assert "2026-01-01" in html

    def test_generate_report_severity_colors(self):
        """Test severity color coding in HTML."""
        generator = HTMLReportGenerator()
        drill_result: Dict[str, Any] = {
            "drill_id": "drill-severity",
            "scenario": {"id": "scenario-sev", "name": "严重程度测试"},
            "start_time": datetime(2026, 1, 1, 10, 0, 0),
            "duration_minutes": 30.0,
            "gaps": [
                {"gap_id": "gap-1", "severity": 1, "category": "test", "description": "low", "remediation": "fix", "rule_id": "r1"},
                {"gap_id": "gap-2", "severity": 2, "category": "test", "description": "medium", "remediation": "fix", "rule_id": "r2"},
                {"gap_id": "gap-3", "severity": 3, "category": "test", "description": "high", "remediation": "fix", "rule_id": "r3"},
                {"gap_id": "gap-4", "severity": 4, "category": "test", "description": "critical", "remediation": "fix", "rule_id": "r4"},
            ],
            "recommendations": [],
            "raw_events": [],
        }

        html = generator.generate_report(drill_result)

        assert "low" in html
        assert "中" in html or "medium" in html
        assert "高" in html or "high" in html
        assert "严重" in html or "critical" in html

    def test_save_to_file(self, tmp_path):
        """Test saving HTML to file."""
        generator = HTMLReportGenerator()
        drill_result = {
            "drill_id": "drill-save",
            "scenario": {"id": "scenario-save", "name": "保存测试"},
            "start_time": datetime(2026, 1, 1, 10, 0, 0),
            "duration_minutes": 15.0,
            "gaps": [],
            "recommendations": [],
            "raw_events": [],
        }

        html = generator.generate_report(drill_result)
        output_path = tmp_path / "report.html"
        result = generator.save_to_file(html, output_path)

        assert result is True
        assert output_path.exists()
        content = output_path.read_text(encoding="utf-8")
        assert "保存测试" in content

    def test_save_to_file_creates_directory(self, tmp_path):
        """Test that save_to_file creates parent directories."""
        generator = HTMLReportGenerator()
        drill_result = {
            "drill_id": "drill-dir",
            "scenario": {"id": "scenario-dir", "name": "目录测试"},
            "start_time": datetime(2026, 1, 1, 10, 0, 0),
            "duration_minutes": 10.0,
            "gaps": [],
            "recommendations": [],
            "raw_events": [],
        }

        html = generator.generate_report(drill_result)
        output_path = tmp_path / "subdir" / "report.html"
        result = generator.save_to_file(html, output_path)

        assert result is True
        assert output_path.exists()

    def test_generate_report_with_real_path(self, tmp_path):
        """Test HTML generation with a real file path."""
        generator = HTMLReportGenerator()
        drill_result = {
            "drill_id": "drill-real",
            "scenario": {"id": "scenario-real", "name": "真实路径测试"},
            "start_time": datetime(2026, 1, 1, 10, 0, 0),
            "duration_minutes": 10.0,
            "gaps": [],
            "recommendations": [],
            "raw_events": [],
        }

        html = generator.generate_report(drill_result)
        output_path = tmp_path / "report.html"
        result = generator.save_to_file(html, output_path)

        assert result is True
        assert output_path.exists()
        content = output_path.read_text(encoding="utf-8")
        assert "真实路径测试" in content

    def test_generate_report_with_template(self, tmp_path):
        """Test HTML generation with template file."""
        template_dir = tmp_path / "templates"
        template_dir.mkdir()
        template_path = template_dir / "drill_report.html"
        template_path.write_text("""
<!DOCTYPE html>
<html>
<head><title>{{ scenario_name }}</title></head>
<body>
<h1>{{ scenario_name }}</h1>
<p>Drill ID: {{ drill_id }}</p>
<p>Total Gaps: {{ total_gaps }}</p>
</body>
</html>
""", encoding="utf-8")

        generator = HTMLReportGenerator(template_path=template_path)
        drill_result = {
            "drill_id": "drill-template",
            "scenario": {"id": "scenario-tmpl", "name": "模板测试"},
            "start_time": datetime(2026, 1, 1, 10, 0, 0),
            "duration_minutes": 30.0,
            "gaps": [],
            "recommendations": [],
            "raw_events": [],
        }

        html = generator.generate_report(drill_result)

        assert "模板测试" in html
        assert "drill-template" in html