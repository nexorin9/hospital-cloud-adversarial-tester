"""缺口到等保SLA条款映射：关联缺口与合规条款，生成合规报告"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional

from pydantic import BaseModel, Field

from src.redteam.detector import Gap


class SLAClause(BaseModel):
    """等保SLA条款数据模型"""
    clause_id: str = Field(..., description="条款编号")
    category: str = Field(..., description="条款类别")
    description: str = Field(..., description="条款描述")
    requirement: str = Field(..., description="合规要求")
    rto_hours: Optional[float] = Field(None, description="RTO要求（小时）")
    rpo_hours: Optional[float] = Field(None, description="RPO要求（小时）")


class ComplianceStatus(str, Enum):
    """合规状态枚举"""
    COMPLIANT = "compliant"
    PARTIAL = "partial"
    NON_COMPLIANT = "non_compliant"
    UNKNOWN = "unknown"


class ComplianceReport(BaseModel):
    """合规检查报告"""
    scenario_name: str
    status: ComplianceStatus
    total_gaps: int
    compliant_items: int
    non_compliant_items: int
    overall_score: float
    details: List[str] = Field(default_factory=list)
    generated_at: datetime = Field(default_factory=datetime.now)


# 内置等保SLA条款集
DEFAULT_SLA_CLAUSES: List[Dict] = [
    {
        "clause_id": "sla-bc-001",
        "category": "业务连续性",
        "description": "核心业务系统须具备应急处置预案",
        "requirement": "应制定核心业务系统应急处置预案，并定期演练",
        "rto_hours": 4.0,
        "rpo_hours": 0.25,
    },
    {
        "clause_id": "sla-bc-002",
        "category": "业务连续性",
        "description": "RTO不应超过4小时",
        "requirement": "系统故障导致业务中断后，应在4小时内恢复",
        "rto_hours": 4.0,
        "rpo_hours": None,
    },
    {
        "clause_id": "sla-bc-003",
        "category": "业务连续性",
        "description": "RPO不应超过15分钟",
        "requirement": "数据丢失恢复点目标不应超过15分钟",
        "rto_hours": None,
        "rpo_hours": 0.25,
    },
    {
        "clause_id": "sla-notify-001",
        "category": "通知与升级",
        "description": "故障发现后10分钟内须通知相关方",
        "requirement": "系统故障须在10分钟内通知负责人",
        "rto_hours": None,
        "rpo_hours": None,
    },
    {
        "clause_id": "sla-notify-002",
        "category": "通知与升级",
        "description": "紧急故障15分钟内须完成升级",
        "requirement": "紧急故障须在15分钟内升级处理",
        "rto_hours": None,
        "rpo_hours": None,
    },
    {
        "clause_id": "sla-security-001",
        "category": "安全审计",
        "description": "关键操作须记录审计日志",
        "requirement": "关键操作须保留审计痕迹90天以上",
        "rto_hours": None,
        "rpo_hours": None,
    },
    {
        "clause_id": "sla-security-002",
        "category": "安全审计",
        "description": "审计日志须防篡改",
        "requirement": "审计日志须有完整性保护机制",
        "rto_hours": None,
        "rpo_hours": None,
    },
    {
        "clause_id": "sla-data-001",
        "category": "数据管理",
        "description": "重要数据须有备份",
        "requirement": "重要数据须定期备份，备份周期不超过24小时",
        "rto_hours": None,
        "rpo_hours": 24.0,
    },
    {
        "clause_id": "sla-data-002",
        "category": "数据管理",
        "description": "备份数据须可恢复",
        "requirement": "备份数据须可恢复，验证周期不超过30天",
        "rto_hours": None,
        "rpo_hours": None,
    },
    {
        "clause_id": "sla-config-001",
        "category": "配置管理",
        "description": "系统配置变更须记录",
        "requirement": "系统配置变更须经审批并记录",
        "rto_hours": None,
        "rpo_hours": None,
    },
    {
        "clause_id": "sla-config-002",
        "category": "配置管理",
        "description": "配置须有版本管理",
        "requirement": "系统配置须有版本控制，可回滚",
        "rto_hours": None,
        "rpo_hours": None,
    },
]


class SLAMapper:
    """缺口到SLA条款映射器"""

    def __init__(self, clauses: Optional[List[SLAClause]] = None):
        """初始化映射器

        Args:
            clauses: SLA条款列表，默认使用内置条款集
        """
        self.clauses: List[SLAClause] = clauses if clauses is not None else create_default_clauses()
        self._sla_map: Dict[str, SLAClause] = {}
        self._build_map()

    def _build_map(self) -> None:
        """构建快速查询映射"""
        self._sla_map = {c.clause_id: c for c in self.clauses}

    def add_clause(self, clause: SLAClause) -> None:
        """添加SLA条款

        Args:
            clause: 要添加的条款
        """
        self.clauses.append(clause)
        self._sla_map[clause.clause_id] = clause

    def add_clauses_from_yaml(self, clauses_data: List[Dict]) -> None:
        """从YAML数据加载条款

        Args:
            clauses_data: 条款字典列表
        """
        for data in clauses_data:
            try:
                clause = SLAClause(**data)
                self.add_clause(clause)
            except Exception:
                continue

    def map_gap_to_clause(self, gap: Gap) -> Optional[SLAClause]:
        """将缺口映射到对应SLA条款

        Args:
            gap: 缺口对象

        Returns:
            对应的SLA条款，若无匹配则返回None
        """
        gap_lower = gap.description.lower() + " " + gap.remediation.lower()

        # 基于关键词匹配
        if any(kw in gap_lower for kw in ["rto", "恢复", "中断", "应急", "备用"]):
            for clause in self.clauses:
                if clause.rto_hours is not None and clause.rto_hours > 0:
                    if any(
                        kw in gap_lower
                        for kw in ["rto", "恢复时间", "业务中断", "应急", "备用"]
                    ):
                        return clause

        if any(kw in gap_lower for kw in ["rpo", "数据", "备份", "丢失", "同步"]):
            for clause in self.clauses:
                if clause.rpo_hours is not None and clause.rpo_hours > 0:
                    if any(
                        kw in gap_lower
                        for kw in ["rpo", "数据丢失", "备份", "恢复点", "同步"]
                    ):
                        return clause

        if any(kw in gap_lower for kw in ["通知", "notify", "升级", "escalate"]):
            for clause in self.clauses:
                if "notify" in clause.clause_id or "升级" in clause.category:
                    return clause

        if any(kw in gap_lower for kw in ["审计", "日志", "audit", "log"]):
            for clause in self.clauses:
                if "security" in clause.clause_id or "审计" in clause.category:
                    return clause

        if any(kw in gap_lower for kw in ["配置", "config", "版本", "version"]):
            for clause in self.clauses:
                if "config" in clause.clause_id or "配置" in clause.category:
                    return clause

        # 默认返回第一条业务连续性相关条款
        for clause in self.clauses:
            if clause.category == "业务连续性":
                return clause

        return None

    def check_compliance_gap(
        self,
        scenario_name: str,
        gaps: List[Gap],
    ) -> ComplianceReport:
        """检查缺口合规情况

        Args:
            scenario_name: 场景名称
            gaps: 缺口列表

        Returns:
            合规报告
        """
        if not gaps:
            return ComplianceReport(
                scenario_name=scenario_name,
                status=ComplianceStatus.COMPLIANT,
                total_gaps=0,
                compliant_items=0,
                non_compliant_items=0,
                overall_score=100.0,
                details=["无缺口数据，合规状态默认达标"],
            )

        compliant_count = 0
        non_compliant_count = 0
        details: List[str] = []

        for gap in gaps:
            clause = self.map_gap_to_clause(gap)
            if clause is None:
                non_compliant_count += 1
                details.append(
                    f"[{gap.gap_id}] 无匹配条款: {gap.description[:50]}..."
                )
                continue

            # 基于severity判断合规性（severity>=3视为不合规）
            if gap.severity < 3:
                compliant_count += 1
                details.append(
                    f"[{gap.gap_id}] {clause.clause_id} 条款: 合规 "
                    f"(severity={gap.severity})"
                )
            else:
                non_compliant_count += 1
                details.append(
                    f"[{gap.gap_id}] {clause.clause_id} 条款: 不合规 "
                    f"(severity={gap.severity}, 要求修复: {gap.remediation[:30]}...)"
                )

        total = len(gaps) if gaps else 1
        score = (compliant_count / total) * 100 if total > 0 else 100.0

        if non_compliant_count == 0:
            status = ComplianceStatus.COMPLIANT
        elif compliant_count > 0:
            status = ComplianceStatus.PARTIAL
        else:
            status = ComplianceStatus.NON_COMPLIANT

        return ComplianceReport(
            scenario_name=scenario_name,
            status=status,
            total_gaps=len(gaps),
            compliant_items=compliant_count,
            non_compliant_items=non_compliant_count,
            overall_score=score,
            details=details,
        )

    def generate_compliance_summary(self, gaps: List[Gap]) -> str:
        """生成简要合规摘要

        Args:
            gaps: 缺口列表

        Returns:
            格式化的合规摘要字符串
        """
        if not gaps:
            return "无缺口数据，合规状态未知"

        compliant_count = sum(1 for g in gaps if g.severity < 3)
        non_compliant_count = len(gaps) - compliant_count
        score = (compliant_count / len(gaps)) * 100

        summary_parts = [
            f"总缺口数: {len(gaps)}",
            f"合规项目: {compliant_count}",
            f"不合规项目: {non_compliant_count}",
            f"合规得分: {score:.1f}",
        ]

        # 按条款类别统计
        clause_stats: Dict[str, int] = {}
        for gap in gaps:
            clause = self.map_gap_to_clause(gap)
            if clause:
                cat = clause.category
                clause_stats[cat] = clause_stats.get(cat, 0) + 1

        if clause_stats:
            summary_parts.append("按类别统计:")
            for cat, count in clause_stats.items():
                summary_parts.append(f"  - {cat}: {count}条")

        return "\n".join(summary_parts)


def create_default_clauses() -> List[SLAClause]:
    """创建默认SLA条款集

    Returns:
        默认SLA条款列表
    """
    clauses = []
    for data in DEFAULT_SLA_CLAUSES:
        try:
            clause = SLAClause(**data)
            clauses.append(clause)
        except Exception:
            continue
    return clauses