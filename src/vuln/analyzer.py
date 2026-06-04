"""Vulnerability gap analysis engine."""
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional

from pydantic import BaseModel, Field

from src.redteam.detector import Gap


class GapCategory(str, Enum):
    """Categories for gap root cause classification."""

    PROCESS_MISSING = "ProcessMissing"
    RESOURCE_INSUFFICIENT = "ResourceInsufficient"
    PERMISSION_GAP = "PermissionGap"
    TIMEOUT_SETTING = "TimeoutSetting"
    CONFIG_ERROR = "ConfigError"


@dataclass
class GapSummary:
    """Summary of gap analysis results."""

    total_gaps: int
    category_counts: Dict[GapCategory, int]
    critical_gaps: List[Gap]
    average_severity: float
    top_root_causes: List[str]


class GapAnalyzer:
    """Analyzes gaps to determine root causes and categories."""

    def __init__(self, gaps: Optional[List[Gap]] = None) -> None:
        """Initialize analyzer.

        Args:
            gaps: Optional initial list of gaps to analyze.
        """
        self.gaps: list[Gap] = gaps if gaps is not None else []
        self.categories: list[GapCategory] = []

    def add_gap(self, gap: Gap) -> None:
        """Add a gap to analyze.

        Args:
            gap: The gap to add.
        """
        self.gaps.append(gap)

    def add_gaps(self, gaps: List[Gap]) -> None:
        """Add multiple gaps to analyze.

        Args:
            gaps: The gaps to add.
        """
        self.gaps.extend(gaps)

    def categorize_gap(self, gap: Gap) -> GapCategory:
        """Categorize a gap by its root cause.

        Args:
            gap: The gap to categorize.

        Returns:
            GapCategory for the gap.
        """
        description_lower = gap.description.lower()
        remediation_lower = gap.remediation.lower()

        combined_text = f"{description_lower} {remediation_lower}"

        if any(
            kw in combined_text
            for kw in ["sop", "流程", "标准操作", "missing procedure", "no process"]
        ):
            category = GapCategory.PROCESS_MISSING
        elif any(
            kw in combined_text
            for kw in ["资源", "resource", "capacity", "扩容", "insufficient"]
        ):
            category = GapCategory.RESOURCE_INSUFFICIENT
        elif any(
            kw in combined_text
            for kw in ["权限", "permission", "access", "authorization"]
        ):
            category = GapCategory.PERMISSION_GAP
        elif any(
            kw in combined_text
            for kw in ["timeout", "超时", "expire", "expiry", "timed out"]
        ):
            category = GapCategory.TIMEOUT_SETTING
        elif any(
            kw in combined_text
            for kw in ["config", "configuration", "配置", "设置错误"]
        ):
            category = GapCategory.CONFIG_ERROR
        else:
            category = GapCategory.PROCESS_MISSING

        return category

    def root_cause_analysis(self, gap: Gap) -> str:
        """Perform root cause analysis for a gap.

        Args:
            gap: The gap to analyze.

        Returns:
            Root cause description string.
        """
        category = self.categorize_gap(gap)

        root_causes = {
            GapCategory.PROCESS_MISSING: (
                "缺少标准化应急流程或 SOP，导致事件响应无据可依"
            ),
            GapCategory.RESOURCE_INSUFFICIENT: (
                "资源配置不足或未预留冗余，无法支撑应急场景下的容量需求"
            ),
            GapCategory.PERMISSION_GAP: (
                "权限配置不当，关键操作需要更高权限或审批流程"
            ),
            GapCategory.TIMEOUT_SETTING: (
                "超时阈值设置不合理，导致降级或切换延迟"
            ),
            GapCategory.CONFIG_ERROR: (
                "配置错误或不一致，导致系统行为偏离预期"
            ),
        }

        return root_causes.get(category, "根本原因待进一步分析")

    def aggregate_gaps_by_category(
        self, gaps: Optional[List[Gap]] = None
    ) -> Dict[GapCategory, List[Gap]]:
        """Aggregate gaps by category.

        Args:
            gaps: Optional gaps list, uses self.gaps if None.

        Returns:
            Dictionary mapping categories to gap lists.
        """
        target_gaps = gaps if gaps is not None else self.gaps
        result: Dict[GapCategory, list[Gap]] = {
            cat: [] for cat in GapCategory
        }

        for gap in target_gaps:
            category = self.categorize_gap(gap)
            result[category].append(gap)

        return result

    def generate_gap_summary(
        self, gaps: Optional[List[Gap]] = None
    ) -> GapSummary:
        """Generate a summary of gap analysis.

        Args:
            gaps: Optional gaps list, uses self.gaps if None.

        Returns:
            GapSummary with aggregated statistics.
        """
        target_gaps = gaps if gaps is not None else self.gaps

        if not target_gaps:
            return GapSummary(
                total_gaps=0,
                category_counts={},
                critical_gaps=[],
                average_severity=0.0,
                top_root_causes=[],
            )

        aggregated = self.aggregate_gaps_by_category(target_gaps)
        category_counts = {
            cat: len(gaps_list) for cat, gaps_list in aggregated.items()
        }

        severity_sum = sum(g.severity for g in target_gaps)
        avg_severity = severity_sum / len(target_gaps)

        critical_gaps = [g for g in target_gaps if g.severity >= 4]

        root_causes_set: set[str] = set()
        for gap in target_gaps:
            root_causes_set.add(self.root_cause_analysis(gap))

        top_root_causes = sorted(root_causes_set, key=lambda x: -len(x))[:5]

        return GapSummary(
            total_gaps=len(target_gaps),
            category_counts=category_counts,
            critical_gaps=critical_gaps,
            average_severity=round(avg_severity, 2),
            top_root_causes=top_root_causes,
        )