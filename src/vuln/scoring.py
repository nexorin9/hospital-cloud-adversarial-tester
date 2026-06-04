"""Severity scoring engine for gap risk assessment."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Tuple

from pydantic import BaseModel, Field


class RiskLevel(str, Enum):
    """Risk level classification."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class SeverityScore(BaseModel):
    """Severity score for a single gap."""
    gap_id: str
    impact_score: float = Field(ge=0, le=100)
    duration_score: float = Field(ge=0, le=100)
    module_weight: float = Field(ge=0, le=10)
    final_score: int = Field(ge=0, le=100)
    risk_level: RiskLevel

    class Config:
        use_enum_values = True


class SeverityScorer:
    """Calculate severity scores for detected gaps."""

    # Default module weights by affected module type
    DEFAULT_MODULE_WEIGHTS: Dict[str, float] = {
        "his": 1.5,
        "emr": 1.4,
        "lis": 1.2,
        "ris": 1.2,
        "pacs": 1.1,
        "pharmacy": 1.3,
        "clinical": 1.6,
        "billing": 1.4,
        "admin": 1.0,
        "infrastructure": 1.7,
        "security": 1.8,
        "default": 1.0,
    }

    # Impact factors for different gap categories
    IMPACT_FACTORS: Dict[str, float] = {
        "ProcessMissing": 1.5,
        "ResourceInsufficient": 1.2,
        "PermissionGap": 1.6,
        "TimeoutSetting": 1.1,
        "ConfigError": 1.3,
        "default": 1.0,
    }

    def __init__(
        self,
        module_weights: Optional[Dict[str, float]] = None,
        impact_factors: Optional[Dict[str, float]] = None,
    ):
        """Initialize scorer with optional custom weights."""
        self.module_weights = module_weights or self.DEFAULT_MODULE_WEIGHTS.copy()
        self.impact_factors = impact_factors or self.IMPACT_FACTORS.copy()

    def calculate_impact_score(self, gap: dict, scenario_card: dict) -> float:
        """Calculate impact score based on affected modules and gap type.

        Args:
            gap: Gap dictionary with 'affected_modules' and 'category' keys
            scenario_card: Scenario card dictionary with 'severity_weight' key

        Returns:
            Impact score between 0 and 100
        """
        affected_modules = gap.get("affected_modules", [])
        if not affected_modules:
            affected_modules = scenario_card.get("affected_modules", [])

        scenario_weight = scenario_card.get("severity_weight", 1.0)

        # Calculate module contribution
        module_scores = []
        for module in affected_modules:
            module_key = module.lower()
            weight = self.module_weights.get(module_key, self.module_weights["default"])
            module_scores.append(weight)

        avg_module_weight = sum(module_scores) / len(module_scores) if module_scores else 1.0

        # Calculate category impact factor
        category = gap.get("category", "default")
        category_factor = self.impact_factors.get(category, self.impact_factors["default"])

        # Base impact score
        impact = avg_module_weight * category_factor * scenario_weight * 40

        return min(100.0, max(0.0, impact))

    def calculate_duration_score(self, gap: dict, scenario_card: dict) -> float:
        """Calculate duration score based on time factors.

        Args:
            gap: Gap dictionary
            scenario_card: Scenario card dictionary with 'duration_hours' key

        Returns:
            Duration score between 0 and 100
        """
        scenario_duration = scenario_card.get("duration_hours", 1)

        # Duration factor: longer outages get higher scores
        # Cap at 72 hours (3 days) for scoring purposes
        effective_duration = min(scenario_duration, 72)

        # Logarithmic scaling: 1h = 20, 8h = 50, 24h = 70, 72h = 100
        import math
        duration_score = 20 + (40 * math.log1p(effective_duration) / math.log1p(72))

        return min(100.0, max(0.0, duration_score))

    def calculate_module_weight(self, affected_module: str) -> float:
        """Get module weight for a specific module.

        Args:
            affected_module: Module name (e.g., 'his', 'emr', 'lis')

        Returns:
            Module weight (0-10)
        """
        key = affected_module.lower()
        return self.module_weights.get(key, self.module_weights["default"])

    def calculate_final_score(
        self, gap: dict, scenario_card: dict
    ) -> Tuple[int, str]:
        """Calculate final combined severity score.

        Args:
            gap: Gap dictionary
            scenario_card: Scenario card dictionary

        Returns:
            Tuple of (final_score 0-100, risk_level string)
        """
        impact = self.calculate_impact_score(gap, scenario_card)
        duration = self.calculate_duration_score(gap, scenario_card)

        # Module weights for affected modules
        affected_modules = gap.get("affected_modules", scenario_card.get("affected_modules", []))
        module_weights = [self.calculate_module_weight(m) for m in affected_modules]
        avg_module_weight = sum(module_weights) / len(module_weights) if module_weights else 1.0

        # Final score formula: weighted combination
        final = (impact * 0.5) + (duration * 0.3) + (avg_module_weight * 10 * 0.2)
        final_int = int(min(100, max(0, final)))

        # Determine risk level
        risk_level = self._get_risk_level(final_int)

        return final_int, risk_level

    def _get_risk_level(self, score: int) -> str:
        """Map score to risk level."""
        if score < 25:
            return RiskLevel.LOW.value
        elif score < 50:
            return RiskLevel.MEDIUM.value
        elif score < 75:
            return RiskLevel.HIGH.value
        else:
            return RiskLevel.CRITICAL.value

    def score_gap(self, gap: dict, scenario_card: dict) -> SeverityScore:
        """Score a single gap and return SeverityScore model.

        Args:
            gap: Gap dictionary with gap_id, category, affected_modules
            scenario_card: Scenario card dictionary

        Returns:
            SeverityScore model instance
        """
        impact = self.calculate_impact_score(gap, scenario_card)
        duration = self.calculate_duration_score(gap, scenario_card)
        affected_modules = gap.get("affected_modules", scenario_card.get("affected_modules", []))
        avg_module_weight = sum(
            self.calculate_module_weight(m) for m in affected_modules
        ) / len(affected_modules) if affected_modules else 1.0

        # Calculate final score
        final = (impact * 0.5) + (duration * 0.3) + (avg_module_weight * 10 * 0.2)
        final_int = int(min(100, max(0, final)))

        risk_level = self._get_risk_level(final_int)

        return SeverityScore(
            gap_id=gap.get("gap_id", "unknown"),
            impact_score=round(impact, 2),
            duration_score=round(duration, 2),
            module_weight=round(avg_module_weight, 2),
            final_score=final_int,
            risk_level=risk_level,
        )

    def score_gaps(self, gaps: List[dict], scenario_card: dict) -> List[SeverityScore]:
        """Score multiple gaps.

        Args:
            gaps: List of gap dictionaries
            scenario_card: Scenario card dictionary

        Returns:
            List of SeverityScore models
        """
        return [self.score_gap(gap, scenario_card) for gap in gaps]