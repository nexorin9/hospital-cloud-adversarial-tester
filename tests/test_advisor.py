"""整改建议生成器测试"""
import pytest

from src.vuln.advisor import (
    GapCategory,
    Priority,
    RemediationAdvisor,
    RemediationRecommendation,
)


class TestRemediationAdvisor:
    """RemediationAdvisor 测试类"""

    def setup_method(self):
        """每个测试方法前初始化"""
        self.advisor = RemediationAdvisor()

    def test_generate_recommendation_process_missing(self):
        """测试 ProcessMissing 类别建议生成"""
        rec = self.advisor.generate_recommendation(
            gap_id="gap-001",
            gap_category=GapCategory.PROCESS_MISSING,
            severity=3,
        )

        assert rec.gap_id == "gap-001"
        assert rec.category == GapCategory.PROCESS_MISSING
        assert rec.priority == Priority.P1_HIGH
        assert len(rec.steps) > 0
        assert rec.estimated_hours > 0

    def test_generate_recommendation_resource_insufficient(self):
        """测试 ResourceInsufficient 类别建议生成"""
        rec = self.advisor.generate_recommendation(
            gap_id="gap-002",
            gap_category=GapCategory.RESOURCE_INSUFFICIENT,
            severity=4,
        )

        assert rec.gap_id == "gap-002"
        assert rec.category == GapCategory.RESOURCE_INSUFFICIENT
        assert rec.priority == Priority.P0_CRITICAL
        assert rec.owner == "信息科"

    def test_generate_recommendation_permission_gap(self):
        """测试 PermissionGap 类别建议生成"""
        rec = self.advisor.generate_recommendation(
            gap_id="gap-003",
            gap_category=GapCategory.PERMISSION_GAP,
        )

        assert rec.category == GapCategory.PERMISSION_GAP
        assert rec.priority == Priority.P0_CRITICAL
        assert rec.owner == "信息科/安全管理员"

    def test_generate_recommendation_timeout_setting(self):
        """测试 TimeoutSetting 类别建议生成"""
        rec = self.advisor.generate_recommendation(
            gap_id="gap-004",
            gap_category=GapCategory.TIMEOUT_SETTING,
            severity=2,
        )

        assert rec.category == GapCategory.TIMEOUT_SETTING
        assert rec.priority == Priority.P2_MEDIUM

    def test_generate_recommendation_config_error(self):
        """测试 ConfigError 类别建议生成"""
        rec = self.advisor.generate_recommendation(
            gap_id="gap-005",
            gap_category=GapCategory.CONFIG_ERROR,
            severity=1,
        )

        assert rec.category == GapCategory.CONFIG_ERROR
        assert rec.priority == Priority.P3_LOW

    def test_severity_overrides_priority(self):
        """测试 severity 优先级覆盖模板优先级"""
        rec_high_severity = self.advisor.generate_recommendation(
            gap_id="gap-test",
            gap_category=GapCategory.TIMEOUT_SETTING,
            severity=5,
        )
        assert rec_high_severity.priority == Priority.P0_CRITICAL

    def test_batch_recommendations_empty(self):
        """测试批量生成空列表"""
        result = self.advisor.generate_batch_recommendations([])
        assert result == []

    def test_batch_recommendations_multiple_gaps(self):
        """测试批量生成多条建议"""
        gaps = [
            {"gap_id": "gap-001", "category": "ProcessMissing", "severity": 3},
            {"gap_id": "gap-002", "category": "ResourceInsufficient", "severity": 5},
            {"gap_id": "gap-003", "category": "PermissionGap", "severity": 4},
        ]

        recommendations = self.advisor.generate_batch_recommendations(gaps)

        assert len(recommendations) == 3
        assert recommendations[0].gap_id == "gap-001"
        assert recommendations[1].gap_id == "gap-002"
        assert recommendations[2].gap_id == "gap-003"

    def test_prioritize_recommendations(self):
        """测试优先级排序"""
        rec1 = self.advisor.generate_recommendation(
            gap_id="gap-001",
            gap_category=GapCategory.TIMEOUT_SETTING,
            severity=2,
        )
        rec2 = self.advisor.generate_recommendation(
            gap_id="gap-002",
            gap_category=GapCategory.PERMISSION_GAP,
            severity=5,
        )
        rec3 = self.advisor.generate_recommendation(
            gap_id="gap-003",
            gap_category=GapCategory.CONFIG_ERROR,
            severity=1,
        )

        sorted_recs = self.advisor.prioritize_recommendations([rec3, rec1, rec2])

        assert sorted_recs[0].gap_id == "gap-002"
        assert sorted_recs[1].gap_id == "gap-001"
        assert sorted_recs[2].gap_id == "gap-003"

    def test_recommendation_model_validation(self):
        """测试 Pydantic 模型校验"""
        rec = RemediationRecommendation(
            gap_id="gap-test",
            category=GapCategory.PROCESS_MISSING,
            priority=Priority.P1_HIGH,
            estimated_hours=16.0,
            steps=[],
            owner="医务部",
            description="测试建议",
        )

        assert rec.gap_id == "gap-test"
        assert rec.category == GapCategory.PROCESS_MISSING
        assert rec.priority == Priority.P1_HIGH
        assert rec.estimated_hours == 16.0

    def test_estimated_hours_non_negative(self):
        """测试 estimated_hours 非负校验"""
        with pytest.raises(Exception):
            RemediationRecommendation(
                gap_id="gap-test",
                category=GapCategory.PROCESS_MISSING,
                priority=Priority.P1_HIGH,
                estimated_hours=-5.0,
            )

    def test_custom_templates(self):
        """测试自定义模板"""
        custom_templates = {
            GapCategory.PROCESS_MISSING: {
                "description": "自定义流程缺失处理",
                "priority": Priority.P2_MEDIUM,
                "estimated_hours": 8.0,
                "steps": [
                    {"description": "自定义步骤1", "estimated_hours": 4.0},
                    {"description": "自定义步骤2", "estimated_hours": 4.0},
                ],
                "default_owner": "自定义部门",
            },
        }

        advisor = RemediationAdvisor(templates=custom_templates)
        rec = advisor.generate_recommendation(
            gap_id="gap-custom",
            gap_category=GapCategory.PROCESS_MISSING,
        )

        assert rec.owner == "自定义部门"
        assert rec.estimated_hours == 8.0