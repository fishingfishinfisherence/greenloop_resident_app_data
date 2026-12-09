from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any


WASTE_TYPES_ZH_TO_KEY: dict[str, str] = {
    "可回收物-塑料": "Plastics",
    "可回收物-纸类": "Paper",
    "可回收物-金属": "Metals",
    "可回收物-玻璃": "Glass Bottles",
    "可回收物-饮料纸盒": "Beverage Cartons",
    "可回收物-小电器/电子": "Small Electrical and Electronic Equipment",
    "可回收物-小家电/电池类": "Rechargeable Batteries",
    "可回收物-荧光灯管": "Fluorescent Lamp",
    "可回收物-纺织品/衣物": "Clothes",
}


@dataclass(frozen=True)
class Coefficients:
    """
    App-level coefficients used for:
    - Points calculation (per waste type)
    - Streak bonus
    - Community bonus
    - Virtual grove / tree quantification
    """

    # Conversions: how to turn "count" into "kg-equivalent" for points/tree calculations.
    # If users input only `kg`, the `count_to_kg_factor_by_waste_type` still supports "count -> kg-equivalent".
    count_to_kg_factor_by_waste_type: dict[str, float]

    # Points: points per kg-equivalent by waste type.
    points_per_kg_by_waste_type: dict[str, float]

    # Streak: bonus rate applied when user verifies consecutive weeks.
    streak_bonus_rate: float
    streak_min_weeks: int

    # Community bonus: if community weekly verified kg-equivalent >= threshold,
    # award points proportional to user contribution that week.
    community_weekly_threshold_kg: float
    community_points_per_kg: float

    # Grove: tree-equivalent per kg-equivalent by waste type.
    tree_per_kg_by_waste_type: dict[str, float]

    # Drops: virtual "water drops" per kg-equivalent by waste type (for orchard growth).
    drops_per_kg_by_waste_type: dict[str, float]

    # Orchard: growth config (single-tree MVP).
    orchard_stage_thresholds: list[float]
    harvest_tokens_per_tree: float

    # How many "growth points" a single spent drop contributes for forest trees.
    # Used by the forest growth system (multi-tree MVP).
    drops_to_growth_points_rate: float

    # Misc constraints
    max_items_per_submission: int = 20

    @staticmethod
    def default() -> "Coefficients":
        # These defaults are "demo-ready": they are stable, editable by admins,
        # and explainable in a hackathon setting (without claiming real-world audited factors).
        default_count_to_kg = {
            "Plastics": 0.25,
            "Paper": 0.20,
            "Metals": 0.10,
            "Glass Bottles": 0.30,
            "Beverage Cartons": 0.25,
            "Small Electrical and Electronic Equipment": 0.50,
            "Rechargeable Batteries": 0.05,
            "Fluorescent Lamp": 0.02,
            "Clothes": 0.80,
        }

        default_points_per_kg = {
            "Plastics": 2.0,
            "Paper": 2.5,
            "Metals": 3.5,
            "Glass Bottles": 2.0,
            "Beverage Cartons": 3.0,
            "Small Electrical and Electronic Equipment": 6.0,
            "Rechargeable Batteries": 12.0,
            "Fluorescent Lamp": 10.0,
            "Clothes": 2.2,
        }

        default_tree_per_kg = {
            # Interpret "treeEquivalent" as "how many small trees worth of annual absorption".
            # Keep numbers small so totals look reasonable.
            "Plastics": 0.002,
            "Paper": 0.004,
            "Metals": 0.003,
            "Glass Bottles": 0.002,
            "Beverage Cartons": 0.0035,
            "Small Electrical and Electronic Equipment": 0.006,
            "Rechargeable Batteries": 0.010,
            "Fluorescent Lamp": 0.009,
            "Clothes": 0.0045,
        }

        default_drops_per_kg = {
            # Keep it intuitive: heavier recyclables grant more drops, premium categories slightly higher.
            "Plastics": 8.0,
            "Paper": 10.0,
            "Metals": 12.0,
            "Glass Bottles": 6.0,
            "Beverage Cartons": 10.0,
            "Small Electrical and Electronic Equipment": 18.0,
            "Rechargeable Batteries": 30.0,
            "Fluorescent Lamp": 25.0,
            "Clothes": 9.0,
        }

        return Coefficients(
            count_to_kg_factor_by_waste_type=default_count_to_kg,
            points_per_kg_by_waste_type=default_points_per_kg,
            streak_bonus_rate=0.10,
            streak_min_weeks=4,
            community_weekly_threshold_kg=100.0,
            community_points_per_kg=0.25,
            tree_per_kg_by_waste_type=default_tree_per_kg,
            drops_per_kg_by_waste_type=default_drops_per_kg,
            # Stage boundaries for 6-stage growth:
            # seed -> sprout -> seedling -> small tree -> big tree -> blooming/fruit
            # `get_tree_stage_info()` treats the last threshold as "harvestable".
            orchard_stage_thresholds=[50.0, 150.0, 350.0, 700.0, 1200.0, 1200.0],
            harvest_tokens_per_tree=1.0,
            drops_to_growth_points_rate=1.0,
        )

    def to_json_dict(self) -> dict[str, Any]:
        return {
            "count_to_kg_factor_by_waste_type": self.count_to_kg_factor_by_waste_type,
            "points_per_kg_by_waste_type": self.points_per_kg_by_waste_type,
            "streak_bonus_rate": self.streak_bonus_rate,
            "streak_min_weeks": self.streak_min_weeks,
            "community_weekly_threshold_kg": self.community_weekly_threshold_kg,
            "community_points_per_kg": self.community_points_per_kg,
            "tree_per_kg_by_waste_type": self.tree_per_kg_by_waste_type,
            "drops_per_kg_by_waste_type": self.drops_per_kg_by_waste_type,
            "orchard_stage_thresholds": self.orchard_stage_thresholds,
            "harvest_tokens_per_tree": self.harvest_tokens_per_tree,
            "drops_to_growth_points_rate": self.drops_to_growth_points_rate,
            "max_items_per_submission": self.max_items_per_submission,
        }

    @staticmethod
    def from_json_dict(d: dict[str, Any]) -> "Coefficients":
        # Minimal validation for MVP.
        def _get_map(key: str) -> dict[str, float]:
            raw = d.get(key, {})
            if not isinstance(raw, dict):
                raise ValueError(f"Invalid map for {key}")
            out: dict[str, float] = {}
            for k, v in raw.items():
                out[str(k)] = float(v)
            return out

        default_thresholds = [50.0, 150.0, 350.0, 700.0, 1200.0, 1200.0]
        raw_thresholds = d.get("orchard_stage_thresholds", default_thresholds)
        thresholds = [float(x) for x in raw_thresholds] if isinstance(raw_thresholds, (list, tuple)) else default_thresholds
        if len(thresholds) != 6:
            thresholds = default_thresholds

        return Coefficients(
            count_to_kg_factor_by_waste_type=_get_map("count_to_kg_factor_by_waste_type"),
            points_per_kg_by_waste_type=_get_map("points_per_kg_by_waste_type"),
            streak_bonus_rate=float(d.get("streak_bonus_rate", 0.10)),
            streak_min_weeks=int(d.get("streak_min_weeks", 4)),
            community_weekly_threshold_kg=float(d.get("community_weekly_threshold_kg", 100.0)),
            community_points_per_kg=float(d.get("community_points_per_kg", 0.25)),
            tree_per_kg_by_waste_type=_get_map("tree_per_kg_by_waste_type"),
            drops_per_kg_by_waste_type=_get_map("drops_per_kg_by_waste_type"),
            orchard_stage_thresholds=thresholds,
            harvest_tokens_per_tree=float(d.get("harvest_tokens_per_tree", 1.0)),
            drops_to_growth_points_rate=float(d.get("drops_to_growth_points_rate", 1.0)),
            max_items_per_submission=int(d.get("max_items_per_submission", 20)),
        )


def waste_key_from_zh_label(zh_label: str) -> str:
    """
    Convert UI waste type label to internal key used in coefficients/mapping.
    Unknown labels fall back to the raw string.
    """

    return WASTE_TYPES_ZH_TO_KEY.get(zh_label, zh_label)


def pretty_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2)
