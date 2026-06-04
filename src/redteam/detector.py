"""Red team gap detection rule engine."""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field

from src.redteam.playbook import PlaybookResult


class ComplianceStatus(str, Enum):
    """SLA compliance status."""

    COMPLIANT = "compliant"
    PARTIAL = "partial"
    NON_COMPLIANT = "non_compliant"
    UNKNOWN = "unknown"


class GapRule(BaseModel):
    """A rule for detecting gaps."""

    rule_id: str = Field(..., description="Unique rule identifier")
    clause_id: str = Field(..., description="SLA clause ID this rule checks")
    description: str = Field(..., description="Rule description")
    expected_action: str = Field(..., description="Expected response action")
    actual_action: Optional[str] = Field(None, description="Actual action taken")
    tolerance: int = Field(0, ge=0, description="Tolerance in minutes")


class Gap(BaseModel):
    """A detected gap between expected and actual."""

    gap_id: str = Field(..., description="Unique gap identifier")
    rule_id: str = Field(..., description="Associated rule ID")
    severity: int = Field(..., ge=1, le=5, description="Severity level 1-5")
    description: str = Field(..., description="Gap description")
    remediation: str = Field(..., description="Remediation recommendation")
    detected_at: datetime = Field(default_factory=datetime.utcnow)


class ComplianceResult(BaseModel):
    """Result of SLA compliance check."""

    scenario_name: str
    status: ComplianceStatus
    gaps_found: int
    compliant_items: int
    overall_score: float
    details: str


class GapDetector:
    """Detects gaps between expected and actual responses."""

    def __init__(self) -> None:
        """Initialize the gap detector."""
        self.rules: list[GapRule] = []
        self.gaps: list[Gap] = []
        self._gap_counter = 0

    def add_rule(self, rule: GapRule) -> None:
        """Add a detection rule.

        Args:
            rule: The rule to add.
        """
        self.rules.append(rule)

    def add_rules_from_yaml(self, rules_data: list[dict]) -> None:
        """Add rules from YAML data.

        Args:
            rules_data: List of rule dictionaries.
        """
        for rule_dict in rules_data:
            try:
                rule = GapRule(**rule_dict)
                self.rules.append(rule)
            except Exception:
                continue

    def detect(self, playbook_result: PlaybookResult) -> list[Gap]:
        """Detect gaps from playbook execution result.

        Args:
            playbook_result: Result of playbook execution.

        Returns:
            List of detected gaps.
        """
        detected_gaps: list[Gap] = []
        self._gap_counter = 0

        for step in playbook_result.playbook.steps:
            if step.gap_detected:
                self._gap_counter += 1
                gap = Gap(
                    gap_id=f"gap-{self._gap_counter:03d}",
                    rule_id=f"rule-{step.step_id}",
                    severity=step.criticality,
                    description=(
                        f"Step '{step.step_id}' expected '{step.expected_action}' "
                        f"but got '{step.actual_action}'"
                    ),
                    remediation=self._suggest_remediation(step),
                )
                detected_gaps.append(gap)
                self.gaps.append(gap)

        return detected_gaps

    def check_sla_compliance(
        self, scenario_name: str, response_records: list
    ) -> ComplianceResult:
        """Check SLA compliance.

        Args:
            scenario_name: Name of the scenario.
            response_records: Response records to check.

        Returns:
            Compliance result.
        """
        compliant_count = sum(
            1 for r in response_records if getattr(r, "approved", False)
        )
        total_count = len(response_records) if response_records else 1
        score = (compliant_count / total_count) * 100 if total_count > 0 else 100.0

        non_compliant = total_count - compliant_count
        if non_compliant == 0:
            status = ComplianceStatus.COMPLIANT
            details = "All responses approved - fully compliant"
        elif compliant_count > 0:
            status = ComplianceStatus.PARTIAL
            details = f"{compliant_count} compliant, {non_compliant} non-compliant"
        else:
            status = ComplianceStatus.NON_COMPLIANT
            details = "No compliant responses found"

        return ComplianceResult(
            scenario_name=scenario_name,
            status=status,
            gaps_found=non_compliant,
            compliant_items=compliant_count,
            overall_score=score,
            details=details,
        )

    def severity_assign(self, gap: Gap) -> int:
        """Assign severity score to a gap.

        Args:
            gap: The gap to score.

        Returns:
            Severity score 1-5.
        """
        return max(1, min(5, gap.severity))

    def _suggest_remediation(self, step) -> str:
        """Suggest remediation for a step with gap.

        Args:
            step: The playbook step with gap.

        Returns:
            Remediation suggestion text.
        """
        gap_keywords = {
            "notify": "制定紧急通知 SOP，明确通知对象和时间要求",
            "escalate": "完善升级流程，定义升级条件和责任人",
            "activate": "准备备用方案，确保快速切换能力",
            "assess": "建立评估标准，形成结构化评估清单",
            "communicate": "完善沟通机制，确保信息及时传递",
        }

        step_lower = step.description.lower()
        for keyword, suggestion in gap_keywords.items():
            if keyword in step_lower:
                return suggestion

        return "建议复盘该步骤，制定针对性改进措施"


def create_default_rules() -> list[GapRule]:
    """Create default detection rules.

    Returns:
        List of default GapRule objects.
    """
    return [
        GapRule(
            rule_id="rto-001",
            clause_id="sla-rto-30",
            description="RTO 30分钟内须启动应急预案",
            expected_action="启动备用系统",
        ),
        GapRule(
            rule_id="rto-002",
            clause_id="sla-rto-60",
            description="RTO 60分钟内须恢复核心业务",
            expected_action="恢复核心业务",
        ),
        GapRule(
            rule_id="rpo-001",
            clause_id="sla-rpo-15",
            description="RPO 15分钟数据同步窗口",
            expected_action="数据同步完成确认",
        ),
        GapRule(
            rule_id="notify-001",
            clause_id="sla-notify-10",
            description="10分钟内须通知相关方",
            expected_action="发送通知",
        ),
        GapRule(
            rule_id="escalate-001",
            clause_id="sla-escalate-15",
            description="15分钟内需完成升级",
            expected_action="完成升级",
        ),
    ]