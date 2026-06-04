"""HTML 报告生成器：生成可打印的 HTML 报告"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from jinja2 import Environment, FileSystemLoader, select_autoescape


class HTMLReportGenerator:
    """HTML 报告生成器"""

    def __init__(self, template_path: Optional[Path] = None):
        """初始化 HTML 报告生成器

        Args:
            template_path: Jinja2 模板路径，默认为 templates/drill_report.html
        """
        if template_path is None:
            template_path = Path(__file__).parent.parent / "templates" / "drill_report.html"

        self.template_path = Path(template_path)
        if self.template_path.exists():
            template_dir = self.template_path.parent
            self.env = Environment(
                loader=FileSystemLoader(str(template_dir)),
                autoescape=select_autoescape(["html", "xml"]),
            )
            self.template = self.env.get_template(self.template_path.name)
        else:
            self.env = None
            self.template = None

    def _build_context(self, drill_result: Dict[str, Any]) -> Dict[str, Any]:
        """从演练结果构建模板上下文"""
        scenario = drill_result.get("scenario", {})
        gaps_data = drill_result.get("gaps", [])
        recommendations_data = drill_result.get("recommendations", [])
        events_data = drill_result.get("raw_events", [])
        score_card_data = drill_result.get("score_card")

        start_time = drill_result.get("start_time")
        if isinstance(start_time, datetime):
            start_time_str = start_time.strftime("%Y-%m-%d %H:%M:%S")
        elif isinstance(start_time, str):
            start_time_str = start_time
        else:
            start_time_str = "N/A"

        end_time = drill_result.get("end_time")
        if isinstance(end_time, datetime):
            end_time_str = end_time.strftime("%Y-%m-%d %H:%M:%S")
        elif isinstance(end_time, str):
            end_time_str = end_time
        else:
            end_time_str = "进行中"

        duration_minutes = drill_result.get("duration_minutes", 0.0)

        critical_count = sum(1 for gap in gaps_data if gap.get("severity", 0) >= 4)

        gaps_formatted = []
        for gap in gaps_data:
            gaps_formatted.append({
                "gap_id": gap.get("gap_id", ""),
                "rule_id": gap.get("rule_id", ""),
                "severity": gap.get("severity", 0),
                "description": gap.get("description", ""),
                "remediation": gap.get("remediation", ""),
                "category": gap.get("category", ""),
            })

        recommendations_formatted = []
        for rec in recommendations_data:
            steps = rec.get("steps", [])
            if isinstance(steps, list):
                steps_formatted = [
                    {"description": s.get("description", ""), "estimated_hours": s.get("estimated_hours", 0)}
                    for s in steps
                ]
            else:
                steps_formatted = []

            recommendations_formatted.append({
                "gap_id": rec.get("gap_id", ""),
                "category": rec.get("category", ""),
                "priority": rec.get("priority", "P2_MEDIUM"),
                "estimated_hours": rec.get("estimated_hours", 0.0),
                "steps": steps_formatted,
                "owner": rec.get("owner", "待定"),
            })

        events_formatted = []
        for event in events_data:
            events_formatted.append({
                "timestamp": event.get("timestamp", ""),
                "hour_offset": event.get("hour_offset", 0),
                "event_type": event.get("event_type", ""),
                "description": event.get("description", ""),
            })

        if score_card_data:
            score_card_formatted = {
                "account_management": score_card_data.get("account_management", 0.0),
                "dependency_chain": score_card_data.get("dependency_chain", 0.0),
                "degradation_sop": score_card_data.get("degradation_sop", 0.0),
                "audit_chain": score_card_data.get("audit_chain", 0.0),
                "overall_score": score_card_data.get("overall_score", 0.0),
            }
        else:
            score_card_formatted = None

        overall_score = 0.0
        if score_card_formatted:
            overall_score = score_card_formatted.get("overall_score", 0.0)
        elif gaps_data:
            avg_severity = sum(g.get("severity", 0) for g in gaps_data) / len(gaps_data)
            overall_score = max(0, 100 - (avg_severity * 20))

        context = {
            "title": "红队演练报告",
            "scenario_name": scenario.get("name", "未知场景"),
            "drill_id": drill_result.get("drill_id", ""),
            "start_time": start_time_str,
            "end_time": end_time_str,
            "duration_minutes": duration_minutes,
            "gaps": gaps_formatted,
            "recommendations": recommendations_formatted,
            "events": events_formatted,
            "score_card": score_card_formatted,
            "total_gaps": len(gaps_formatted),
            "critical_gaps": critical_count,
            "total_recommendations": len(recommendations_formatted),
            "overall_score": overall_score,
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }

        return context

    def generate_report(self, drill_result: Dict[str, Any]) -> str:
        """生成 HTML 报告

        Args:
            drill_result: 演练结果字典

        Returns:
            渲染后的 HTML 字符串
        """
        context = self._build_context(drill_result)

        if self.template is not None:
            return self.template.render(**context)
        else:
            return self._generate_fallback_html(context)

    def _generate_fallback_html(self, context: Dict[str, Any]) -> str:
        """生成后备 HTML（当模板文件不存在时）"""
        gaps = context.get("gaps", [])
        recommendations = context.get("recommendations", [])
        score_card = context.get("score_card")

        gaps_html = ""
        if gaps:
            gaps_html = "<table><thead><tr><th>Gap ID</th><th>严重程度</th><th>类别</th><th>描述</th><th>整改建议</th></tr></thead><tbody>"
            for gap in gaps:
                severity = gap.get("severity", 0)
                if severity >= 4:
                    severity_label = "严重"
                    severity_class = "critical"
                elif severity == 3:
                    severity_label = "高"
                    severity_class = "high"
                elif severity == 2:
                    severity_label = "中"
                    severity_class = "medium"
                else:
                    severity_label = "低"
                    severity_class = "low"

                gaps_html += f"""
                <tr>
                    <td>{gap.get('gap_id', '')}</td>
                    <td><span class="severity-badge {severity_class}">{severity_label}</span></td>
                    <td>{gap.get('category', '')}</td>
                    <td>{gap.get('description', '')}</td>
                    <td>{gap.get('remediation', '')}</td>
                </tr>"""
            gaps_html += "</tbody></table>"
        else:
            gaps_html = "<p>未发现漏洞</p>"

        recs_html = ""
        if recommendations:
            recs_html = "<div class='recommendations-list'>"
            for rec in recommendations:
                recs_html += f"""
                <div class='recommendation-item'>
                    <div class='recommendation-header'>
                        <span class='recommendation-title'>{rec.get('gap_id', '')} - {rec.get('category', '')}</span>
                        <span class='priority-badge {rec.get('priority', 'P2_MEDIUM')}'>{rec.get('priority', 'P2_MEDIUM')}</span>
                        <span>预计 {rec.get('estimated_hours', 0)} 小时 · {rec.get('owner', '待定')}</span>
                    </div>
                </div>"""
            recs_html += "</div>"
        else:
            recs_html = "<p>无整改建议</p>"

        score_html = ""
        if score_card:
            score_html = f"""
            <section id="score-card">
                <h2>评分卡</h2>
                <div class="score-overview">
                    <div class="score-item">
                        <div class="score-value">{score_card.get('account_management', 0)}</div>
                        <div class="score-label">账号管理能力</div>
                    </div>
                    <div class="score-item">
                        <div class="score-value">{score_card.get('dependency_chain', 0)}</div>
                        <div class="score-label">依赖链路冗余</div>
                    </div>
                    <div class="score-item">
                        <div class="score-value">{score_card.get('degradation_sop', 0)}</div>
                        <div class="score-label">降级SOP完备</div>
                    </div>
                    <div class="score-item">
                        <div class="score-value">{score_card.get('audit_chain', 0)}</div>
                        <div class="score-label">审计链完整性</div>
                    </div>
                </div>
                <div style="text-align: center; padding: 1rem; background: var(--bg-secondary); border-radius: 0.5rem;">
                    <div style="font-size: 1.25rem; font-weight: 700;">综合评分：{score_card.get('overall_score', 0)}</div>
                </div>
            </section>"""

        return f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <title>{context.get('title', '红队演练报告')}</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; margin: 2rem; }}
        .summary-cards {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 1rem; margin-bottom: 2rem; }}
        .summary-card {{ background: #f9fafb; padding: 1rem; border-radius: 0.5rem; text-align: center; }}
        .summary-card .value {{ font-size: 2rem; font-weight: 700; }}
        table {{ width: 100%; border-collapse: collapse; margin-bottom: 1rem; }}
        th, td {{ border: 1px solid #e5e7eb; padding: 0.75rem; text-align: left; }}
        th {{ background: #f9fafb; }}
        .severity-badge {{ padding: 0.25rem 0.75rem; border-radius: 9999px; font-size: 0.75rem; font-weight: 600; color: white; }}
        .severity-badge.low {{ background: #22c55e; }}
        .severity-badge.medium {{ background: #eab308; color: #1f2937; }}
        .severity-badge.high {{ background: #f97316; }}
        .severity-badge.critical {{ background: #ef4444; }}
        .priority-badge {{ padding: 0.125rem 0.5rem; border-radius: 0.25rem; font-size: 0.75rem; font-weight: 600; }}
        .priority-badge.P0_CRITICAL {{ background: #dc2626; color: white; }}
        .priority-badge.P1_HIGH {{ background: #f97316; color: white; }}
        .priority-badge.P2_MEDIUM {{ background: #eab308; color: #1f2937; }}
        .priority-badge.P3_LOW {{ background: #6b7280; color: white; }}
        @media print {{ body {{ font-size: 12px; }} }}
    </style>
</head>
<body>
    <h1>{context.get('title', '红队演练报告')}</h1>
    <p>场景：{context.get('scenario_name', '')} | 演练ID：{context.get('drill_id', '')} | 开始时间：{context.get('start_time', '')} | 持续时间：{context.get('duration_minutes', 0)} 分钟</p>

    <div class="summary-cards">
        <div class="summary-card">
            <div class="value">{context.get('total_gaps', 0)}</div>
            <div>漏洞总数</div>
        </div>
        <div class="summary-card">
            <div class="value">{context.get('critical_gaps', 0)}</div>
            <div>严重漏洞</div>
        </div>
        <div class="summary-card">
            <div class="value">{context.get('total_recommendations', 0)}</div>
            <div>整改建议</div>
        </div>
        <div class="summary-card">
            <div class="value">{context.get('overall_score', 0)}</div>
            <div>综合评分</div>
        </div>
    </div>

    <h2>漏洞清单</h2>
    {gaps_html}

    <h2>整改建议</h2>
    {recs_html}

    {score_html}

    <footer>
        <p>报告生成时间：{context.get('generated_at', '')}</p>
    </footer>
</body>
</html>"""

    def save_to_file(self, html: str, path: Path) -> bool:
        """保存 HTML 到文件

        Args:
            html: HTML 字符串
            path: 输出文件路径

        Returns:
            是否成功保存
        """
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(html, encoding="utf-8")
            return True
        except Exception:
            return False