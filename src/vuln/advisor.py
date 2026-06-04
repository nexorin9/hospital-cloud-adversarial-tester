"""整改建议生成器：基于缺口类型和 severity 生成结构化整改建议"""
from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class GapCategory(str, Enum):
    """缺口类别枚举"""
    PROCESS_MISSING = "ProcessMissing"
    RESOURCE_INSUFFICIENT = "ResourceInsufficient"
    PERMISSION_GAP = "PermissionGap"
    TIMEOUT_SETTING = "TimeoutSetting"
    CONFIG_ERROR = "ConfigError"


class Priority(str, Enum):
    """优先级枚举"""
    P0_CRITICAL = "P0_CRITICAL"
    P1_HIGH = "P1_HIGH"
    P2_MEDIUM = "P2_MEDIUM"
    P3_LOW = "P3_LOW"


class RemediationStep(BaseModel):
    """整改步骤"""
    step_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    description: str
    estimated_hours: float = Field(ge=0)
    owner: str = Field(default="待定")


class RemediationRecommendation(BaseModel):
    """整改建议数据模型"""
    gap_id: str
    category: GapCategory
    priority: Priority
    estimated_hours: float = Field(ge=0)
    steps: List[RemediationStep] = Field(default_factory=list)
    owner: str = Field(default="待定")
    created_at: datetime = Field(default_factory=datetime.now)
    description: str = ""

    class Config:
        use_enum_values = True


# 内置模板
TEMPLATES: Dict[GapCategory, Dict[str, Any]] = {
    GapCategory.PROCESS_MISSING: {
        "description": "缺少标准操作流程，建议制定 SOP 并培训相关人员",
        "priority": Priority.P1_HIGH,
        "estimated_hours": 16.0,
        "steps": [
            {"description": "调研现有流程缺失点", "estimated_hours": 4.0},
            {"description": "制定标准操作流程（SOP）", "estimated_hours": 8.0},
            {"description": "组织相关人员进行培训", "estimated_hours": 4.0},
        ],
        "default_owner": "医务部",
    },
    GapCategory.RESOURCE_INSUFFICIENT: {
        "description": "资源不足，建议进行资源扩容或优化配置",
        "priority": Priority.P1_HIGH,
        "estimated_hours": 24.0,
        "steps": [
            {"description": "评估当前资源使用情况", "estimated_hours": 4.0},
            {"description": "制定资源扩容方案", "estimated_hours": 8.0},
            {"description": "实施扩容或优化", "estimated_hours": 8.0},
            {"description": "验证扩容效果", "estimated_hours": 4.0},
        ],
        "default_owner": "信息科",
    },
    GapCategory.PERMISSION_GAP: {
        "description": "权限配置存在风险，建议进行权限审计和调整",
        "priority": Priority.P0_CRITICAL,
        "estimated_hours": 12.0,
        "steps": [
            {"description": "进行权限审计", "estimated_hours": 4.0},
            {"description": "识别过度权限", "estimated_hours": 4.0},
            {"description": "调整权限配置", "estimated_hours": 4.0},
        ],
        "default_owner": "信息科/安全管理员",
    },
    GapCategory.TIMEOUT_SETTING: {
        "description": "超时配置不当，建议调整超时阈值",
        "priority": Priority.P2_MEDIUM,
        "estimated_hours": 4.0,
        "steps": [
            {"description": "分析超时原因", "estimated_hours": 1.0},
            {"description": "调整超时配置", "estimated_hours": 1.0},
            {"description": "验证配置生效", "estimated_hours": 2.0},
        ],
        "default_owner": "信息科",
    },
    GapCategory.CONFIG_ERROR: {
        "description": "配置错误，建议进行配置修正和验证",
        "priority": Priority.P2_MEDIUM,
        "estimated_hours": 8.0,
        "steps": [
            {"description": "定位配置错误", "estimated_hours": 2.0},
            {"description": "修正配置", "estimated_hours": 4.0},
            {"description": "验证配置正确性", "estimated_hours": 2.0},
        ],
        "default_owner": "信息科",
    },
}


class RemediationAdvisor:
    """整改建议生成器"""

    def __init__(self, templates: Optional[Dict[GapCategory, Dict[str, Any]]] = None):
        self.templates_by_category = templates or TEMPLATES

    def generate_recommendation(
        self,
        gap_id: str,
        gap_category: GapCategory,
        severity: Optional[int] = None,
    ) -> RemediationRecommendation:
        """生成单条整改建议"""
        template = self.templates_by_category.get(
            gap_category,
            {
                "description": "未分类缺口，建议人工评估",
                "priority": Priority.P2_MEDIUM,
                "estimated_hours": 8.0,
                "steps": [
                    {"description": "人工评估缺口", "estimated_hours": 4.0},
                    {"description": "制定整改计划", "estimated_hours": 4.0},
                ],
                "default_owner": "待定",
            },
        )

        priority = template["priority"]
        if severity is not None:
            if severity >= 4:
                priority = Priority.P0_CRITICAL
            elif severity >= 3:
                priority = Priority.P1_HIGH
            elif severity >= 2:
                priority = Priority.P2_MEDIUM
            else:
                priority = Priority.P3_LOW

        steps = [
            RemediationStep(
                description=s["description"],
                estimated_hours=s["estimated_hours"],
                owner=template.get("default_owner", "待定"),
            )
            for s in template.get("steps", [])
        ]

        return RemediationRecommendation(
            gap_id=gap_id,
            category=gap_category,
            priority=priority,
            estimated_hours=sum(s.estimated_hours for s in steps),
            steps=steps,
            owner=template.get("default_owner", "待定"),
            description=template["description"],
        )

    def generate_batch_recommendations(
        self,
        gaps: List[Dict[str, Any]],
    ) -> List[RemediationRecommendation]:
        """批量生成整改建议"""
        if not gaps:
            return []

        recommendations = []
        for gap in gaps:
            gap_id = gap.get("gap_id", str(uuid.uuid4()))
            category_str = gap.get("category", "ProcessMissing")
            severity = gap.get("severity")

            try:
                if isinstance(category_str, str):
                    category = GapCategory(category_str)
                else:
                    category = category_str
            except ValueError:
                category = GapCategory.PROCESS_MISSING

            rec = self.generate_recommendation(gap_id, category, severity)
            recommendations.append(rec)

        return recommendations

    def prioritize_recommendations(
        self,
        recommendations: List[RemediationRecommendation],
    ) -> List[RemediationRecommendation]:
        """按优先级排序整改建议"""
        priority_order = {
            Priority.P0_CRITICAL: 0,
            Priority.P1_HIGH: 1,
            Priority.P2_MEDIUM: 2,
            Priority.P3_LOW: 3,
        }

        return sorted(
            recommendations,
            key=lambda r: (
                priority_order.get(r.priority, 99),
                r.estimated_hours,
            ),
        )