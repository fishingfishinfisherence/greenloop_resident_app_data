from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Iterable, Optional

from .coefficients import Coefficients


def parse_float(v: object, default: float = 0.0) -> float:
    if v is None:
        return default
    try:
        return float(v)  # type: ignore[arg-type]
    except Exception:
        return default


def parse_int(v: object, default: int = 0) -> int:
    if v is None:
        return default
    try:
        return int(v)  # type: ignore[arg-type]
    except Exception:
        return default


def week_start_iso(dt: datetime) -> str:
    """
    Week start as ISO date (YYYY-MM-DD) for Monday 00:00 UTC.
    """
    dt_utc = dt.astimezone(timezone.utc)
    # weekday: Monday=0
    days_to_monday = dt_utc.weekday()
    monday = datetime(dt_utc.year, dt_utc.month, dt_utc.day, tzinfo=timezone.utc)
    monday = monday.replace(hour=0, minute=0, second=0, microsecond=0)
    monday = monday.replace()  # for clarity
    monday = monday - timedelta(days=days_to_monday)
    return monday.date().isoformat()


@dataclass(frozen=True)
class SubmissionItemInput:
    waste_type: str
    kg: float = 0.0
    count: int = 0


@dataclass(frozen=True)
class ItemResult:
    waste_type: str
    kg: float
    count: int
    quantity_kg_equivalent: float
    points_awarded: float
    trees_equivalent: float


def calc_item_equivalent_kg(item: SubmissionItemInput, coeffs: Coefficients) -> float:
    count_factor = coeffs.count_to_kg_factor_by_waste_type.get(item.waste_type, 0.2)
    return max(0.0, item.kg + item.count * count_factor)


def calc_item_points_and_trees(item: SubmissionItemInput, coeffs: Coefficients) -> ItemResult:
    qty_kg = calc_item_equivalent_kg(item, coeffs)
    points_per_kg = coeffs.points_per_kg_by_waste_type.get(item.waste_type, 1.0)
    trees_per_kg = coeffs.tree_per_kg_by_waste_type.get(item.waste_type, 0.0)
    points = qty_kg * points_per_kg
    trees = qty_kg * trees_per_kg
    return ItemResult(
        waste_type=item.waste_type,
        kg=item.kg,
        count=item.count,
        quantity_kg_equivalent=qty_kg,
        points_awarded=points,
        trees_equivalent=trees,
    )


def calc_submission_totals(items: Iterable[SubmissionItemInput], coeffs: Coefficients) -> dict[str, object]:
    results = [calc_item_points_and_trees(i, coeffs) for i in items]
    total_points = sum(r.points_awarded for r in results)
    total_trees = sum(r.trees_equivalent for r in results)
    total_qty_kg = sum(r.quantity_kg_equivalent for r in results)
    return {
        "item_results": results,
        "points_immediate": total_points,
        "trees_equivalent": total_trees,
        "quantity_kg_equivalent_total": total_qty_kg,
    }
