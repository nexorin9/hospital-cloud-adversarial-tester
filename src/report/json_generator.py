"""JSON 结构化报告生成器：输出漏洞清单、severity 评分、整改建议的完整 JSON"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class SeverityColor:
    """severity 颜色映射"""
    INFO = "info"
    WARN = "warn"
    CRITICAL = "critical"

    @classmethod
    def from_level(cls, level: int) -> str:
        if level <= 1:
            return cls.INFO
        elif level == 2:
            return cls.WARN
        else:
            return cls.CRITICAL


class RawEvent(BaseModel):
    """原始事件"""
    timestamp: str
    hour_offset: int
    event_type: str
    description: str


class GapItem(BaseModel):
    """漏洞条目"""
    gap_id: str
    rule_id: str
    severity: int
    severity_color: str
    description: str
    remediation: str
    category: str
    detected_at: str


class RecommendationItem(BaseModel):
    """整改建议条目"""
    gap_id: str
    category: str
    priority: str
    estimated_hours: float
    steps: List[Dict[str, Any]]
    owner: str


class ScoreCardData(BaseModel):
    """评分卡数据"""
    account_management: float = 0.0
    dependency_chain: float = 0.0
    degradation_sop: float = 0.0
    audit_chain: float = 0.0
    overall_score: float = 0.0


class DrillReportJSON(BaseModel):
    """演练报告 JSON 数据模型"""
    drill_id: str
    scenario_name: str
    scenario_id: str
    start_time: str
    end_time: Optional[str] = None
    duration_minutes: float = 0.0
    gaps: List[GapItem] = Field(default_factory=list)
    recommendations: List[RecommendationItem] = Field(default_factory=list)
    score_card: Optional[ScoreCardData] = None
    raw_events: List[RawEvent] = Field(default_factory=list)
    total_gaps: int = 0
    critical_gaps: int = 0
    generated_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class JSONReportGenerator:
    """JSON 报告生成器"""

    def __init__(self, output_dir: Optional[Path] = None):
        self.output_dir = output_dir

    def generate_report(
        self,
        drill_result: Dict[str, Any],
    ) -> DrillReportJSON:
        """从演练结果生成 JSON 报告"""
        scenario = drill_result.get("scenario", {})
        scenario_name = scenario.get("name", "Unknown")
        scenario_id = scenario.get("id", "")

        start_time = drill_result.get("start_time")
        if isinstance(start_time, datetime):
            start_time_str = start_time.isoformat()
        elif isinstance(start_time, str):
            start_time_str = start_time
        else:
            start_time_str = datetime.utcnow().isoformat()

        end_time = drill_result.get("end_time")
        if isinstance(end_time, datetime):
            end_time_str = end_time.isoformat()
        elif isinstance(end_time, str):
            end_time_str = end_time
        else:
            end_time_str = None

        duration_minutes = drill_result.get("duration_minutes", 0.0)

        gaps_data = drill_result.get("gaps", [])
        gap_items = []
        critical_count = 0

        for gap in gaps_data:
            severity = gap.get("severity", 1)
            severity_color = SeverityColor.from_level(severity)
            if severity >= 4:
                critical_count += 1

            gap_items.append(
                GapItem(
                    gap_id=gap.get("gap_id", ""),
                    rule_id=gap.get("rule_id", ""),
                    severity=severity,
                    severity_color=severity_color,
                    description=gap.get("description", ""),
                    remediation=gap.get("remediation", ""),
                    category=gap.get("category", ""),
                    detected_at=gap.get("detected_at", datetime.utcnow().isoformat()),
                )
            )

        recommendations_data = drill_result.get("recommendations", [])
        recommendation_items = []
        for rec in recommendations_data:
            recommendation_items.append(
                RecommendationItem(
                    gap_id=rec.get("gap_id", ""),
                    category=rec.get("category", ""),
                    priority=rec.get("priority", "P2_MEDIUM"),
                    estimated_hours=rec.get("estimated_hours", 0.0),
                    steps=rec.get("steps", []),
                    owner=rec.get("owner", "待定"),
                )
            )

        raw_events_data = drill_result.get("raw_events", [])
        raw_events = []
        for event in raw_events_data:
            raw_events.append(
                RawEvent(
                    timestamp=event.get("timestamp", ""),
                    hour_offset=event.get("hour_offset", 0),
                    event_type=event.get("event_type", ""),
                    description=event.get("description", ""),
                )
            )

        score_card_data = drill_result.get("score_card")
        if score_card_data:
            score_card = ScoreCardData(
                account_management=score_card_data.get("account_management", 0.0),
                dependency_chain=score_card_data.get("dependency_chain", 0.0),
                degradation_sop=score_card_data.get("degradation_sop", 0.0),
                audit_chain=score_card_data.get("audit_chain", 0.0),
                overall_score=score_card_data.get("overall_score", 0.0),
            )
        else:
            score_card = None

        drill_id = drill_result.get("drill_id", "")

        return DrillReportJSON(
            drill_id=drill_id,
            scenario_name=scenario_name,
            scenario_id=scenario_id,
            start_time=start_time_str,
            end_time=end_time_str,
            duration_minutes=duration_minutes,
            gaps=gap_items,
            recommendations=recommendation_items,
            score_card=score_card,
            raw_events=raw_events,
            total_gaps=len(gap_items),
            critical_gaps=critical_count,
        )

    def serialize_to_json(self, report: DrillReportJSON) -> str:
        """序列化为 JSON 字符串"""
        return json.dumps(
            report.model_dump(mode="json"),
            ensure_ascii=False,
            indent=2,
        )

    def save_to_file(self, report: DrillReportJSON, path: Path) -> bool:
        """保存到文件"""
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            json_str = self.serialize_to_json(report)
            path.write_text(json_str, encoding="utf-8")
            return True
        except Exception:
            return False