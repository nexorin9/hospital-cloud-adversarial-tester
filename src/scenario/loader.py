"""Scenario card loader and validator."""
import json
from pathlib import Path
from typing import List, Tuple, Optional

from src.scenario.card import ScenarioCard, FaultType


class ScenarioCardLibrary:
    """Library management for all loaded scenario cards."""

    def __init__(self) -> None:
        self._cards: dict[str, ScenarioCard] = {}

    def add_card(self, card: ScenarioCard) -> None:
        self._cards[card.id] = card

    def get_card(self, card_id: str) -> Optional[ScenarioCard]:
        return self._cards.get(card_id)

    def get_all_cards(self) -> List[ScenarioCard]:
        return list(self._cards.values())

    def get_by_fault_type(self, fault_type: FaultType) -> List[ScenarioCard]:
        return [c for c in self._cards.values() if c.fault_type == fault_type]

    def __len__(self) -> int:
        return len(self._cards)


def load_scenario_from_file(path: str | Path) -> ScenarioCard:
    """Load a single scenario card from a JSON file."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Scenario file not found: {path}")

    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    return ScenarioCard(**data)


def load_scenarios_from_dir(dir_path: str | Path) -> List[ScenarioCard]:
    """Load all scenario cards from a directory."""
    dir_path = Path(dir_path)
    if not dir_path.is_dir():
        raise NotADirectoryError(f"Directory not found: {dir_path}")

    cards = []
    for json_file in sorted(dir_path.glob("*.json")):
        try:
            card = load_scenario_from_file(json_file)
            cards.append(card)
        except Exception:
            continue  # skip invalid files

    return cards


def validate_scenario(card: ScenarioCard) -> Tuple[bool, List[str]]:
    """Validate a scenario card, returning (is_valid, error_list)."""
    errors: List[str] = []

    try:
        # Pydantic validation already done in __init__
        if card.duration_hours <= 0:
            errors.append("duration_hours must be positive")
        if not card.events:
            errors.append("events cannot be empty")
        if not card.affected_modules:
            errors.append("affected_modules cannot be empty")
        if card.severity_weight < 0 or card.severity_weight > 10:
            errors.append("severity_weight must be between 0 and 10")
    except Exception as e:
        errors.append(str(e))

    return (len(errors) == 0, errors)