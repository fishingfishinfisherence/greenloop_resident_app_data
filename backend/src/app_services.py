from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from functools import wraps
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import json
from typing import Iterable, Optional

from .coeff_store import load_coefficients, update_coefficients
from .coefficients import Coefficients
from .db import AppStatus, new_id
from .reward_calc import (
    SubmissionItemInput,
    calc_item_points_and_trees,
    calc_item_equivalent_kg,
    week_start_iso,
)


STATUSES = AppStatus()


@contextmanager
def write_transaction(conn: sqlite3.Connection):
    """Reserve the writer before reading balances. Keep an outer transaction intact."""
    if conn.in_transaction:
        conn.execute("SAVEPOINT reward_write")
        try:
            yield
        except BaseException:
            conn.execute("ROLLBACK TO reward_write")
            raise
        finally:
            conn.execute("RELEASE reward_write")
    else:
        with conn:
            conn.execute("BEGIN IMMEDIATE")
            yield


def atomic_write(fn):
    @wraps(fn)
    def wrapped(conn, *args, **kwargs):
        with write_transaction(conn):
            return fn(conn, *args, **kwargs)
    return wrapped


def get_user_balance(conn: sqlite3.Connection, user_id: str) -> float:
    row = conn.execute(
        "SELECT COALESCE(SUM(delta_points), 0) as balance FROM points_ledger WHERE user_id = ?",
        (user_id,),
    ).fetchone()
    return float(row["balance"])


def get_user_drops_balance(conn: sqlite3.Connection, user_id: str) -> float:
    row = conn.execute(
        "SELECT COALESCE(SUM(delta_drops), 0) as balance FROM drops_ledger WHERE user_id = ?",
        (user_id,),
    ).fetchone()
    return float(row["balance"])


def get_user_harvest_token_balance(conn: sqlite3.Connection, user_id: str) -> float:
    row = conn.execute(
        "SELECT COALESCE(SUM(delta_tokens), 0) as balance FROM harvest_token_ledger WHERE user_id = ?",
        (user_id,),
    ).fetchone()
    return float(row["balance"])


def get_user_total_recycled_verified_kg(conn: sqlite3.Connection, user_id: str) -> float:
    """Sum of kg-equivalent across verified submission line items for this user."""
    row = conn.execute(
        """
        SELECT COALESCE(SUM(rsi.quantity_kg_equivalent), 0) AS total_kg
        FROM recycling_submissions rs
        JOIN recycling_submission_items rsi ON rsi.submission_id = rs.id
        WHERE rs.user_id = ? AND rs.status = ?
        """,
        (user_id, STATUSES.SUBMISSION_VERIFIED),
    ).fetchone()
    return float(row["total_kg"] or 0) if row else 0.0


def get_user_total_recycled_verified_item_count(conn: sqlite3.Connection, user_id: str) -> int:
    """Sum of item counts across verified submission line items for this user."""
    row = conn.execute(
        """
        SELECT COALESCE(SUM(rsi.count), 0) AS total_cnt
        FROM recycling_submissions rs
        JOIN recycling_submission_items rsi ON rsi.submission_id = rs.id
        WHERE rs.user_id = ? AND rs.status = ?
        """,
        (user_id, STATUSES.SUBMISSION_VERIFIED),
    ).fetchone()
    return int(row["total_cnt"] or 0) if row else 0


@atomic_write
def get_or_create_user_tree(conn: sqlite3.Connection, user_id: str) -> sqlite3.Row:
    tree = conn.execute(
        "SELECT * FROM orchard_trees WHERE user_id = ? ORDER BY planted_at DESC LIMIT 1",
        (user_id,),
    ).fetchone()
    if tree:
        return tree

    user = conn.execute("SELECT community_id FROM users WHERE id = ?", (user_id,)).fetchone()
    community_id = user["community_id"] if user else None
    now = datetime.now(timezone.utc).isoformat()
    tree_id = new_id("tree")
    conn.execute(
        """
        INSERT INTO orchard_trees
            (id, user_id, community_id, tree_name, stage_index, progress_drops, planted_at, updated_at, harvested_count)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (tree_id, user_id, community_id, "Community Tree", 0, 0.0, now, now, 0),
    )
    return conn.execute("SELECT * FROM orchard_trees WHERE id = ?", (tree_id,)).fetchone()


def get_tree_stage_info(coeffs: Coefficients, progress_drops: float) -> tuple[int, float, float, bool]:
    """
    Returns:
    - stage_index: current stage index (0-based)
    - stage_start: inclusive start progress
    - stage_end: threshold to finish current stage
    - harvestable: True if progress exceeds final threshold
    """
    thresholds = list(coeffs.orchard_stage_thresholds)
    if not thresholds:
        thresholds = [100.0]
    if progress_drops >= thresholds[-1]:
        return len(thresholds) - 1, thresholds[-2] if len(thresholds) > 1 else 0.0, thresholds[-1], True
    prev = 0.0
    for idx, t in enumerate(thresholds):
        if progress_drops < t:
            return idx, prev, t, False
        prev = t
    return len(thresholds) - 1, thresholds[-1], thresholds[-1], True


FOREST_MAX_SLOTS = 16
# Streamlit 森林网格当前展示 12 格；图鉴种植与此对齐，避免种到「看不见」的槽位。
FOREST_GRID_SLOTS = 12

CATALOG_FRUIT_SPECIES: frozenset[str] = frozenset(
    {"apple", "orange", "persimmon", "lemon", "cherry", "coconut"}
)
CATALOG_FRUIT_LABELS_ZH: dict[str, str] = {
    "apple": "苹果",
    "orange": "橘子",
    "persimmon": "柿子",
    "lemon": "柠檬",
    "cherry": "樱桃",
    "coconut": "椰果",
}


def _forest_species_from_waste_type(waste_type: str) -> str:
    """
    Map detailed waste types to 4 canonical tree species for the forest grid.
    Canonical species:
    - oak (paper)
    - apple (metals)
    - cherry (glass/electronic/misc)
    - palm (plastics)
    """
    if waste_type == "Paper":
        return "oak"
    if waste_type == "Metals":
        return "apple"
    if waste_type == "Plastics":
        return "palm"
    # Everything else goes to cherry for the MVP (glass bottles, cartons, batteries, etc.).
    return "cherry"


def _forest_next_available_slot(conn: sqlite3.Connection, user_id: str, *, max_slots: int = FOREST_MAX_SLOTS) -> Optional[int]:
    rows = conn.execute(
        "SELECT slot_index FROM forest_trees WHERE user_id = ?",
        (user_id,),
    ).fetchall()
    used = {int(r["slot_index"]) for r in rows}
    for i in range(max_slots):
        if i not in used:
            return i
    return None


def plant_forest_tree_from_submission(
    conn: sqlite3.Connection,
    *,
    user_id: str,
    species: str,
    growth_points: float,
    source_submission_id: str,
    source_verified_at: str,
) -> Optional[str]:
    """
    One verified recycling submission -> one new forest tree seedling.
    Returns the created forest_tree.id (or None if the forest is full).
    """
    slot_index = _forest_next_available_slot(conn, user_id, max_slots=FOREST_MAX_SLOTS)
    if slot_index is None:
        return None

    now = datetime.now(timezone.utc).isoformat()
    ft_id = new_id("ft")

    # Stage index is derived from growth_points, but we don't persist it for MVP flexibility.
    conn.execute(
        """
        INSERT INTO forest_trees
            (id, user_id, slot_index, species, source_submission_id, source_verified_at,
             growth_points, reward_claimed, planted_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
        """,
        (
            ft_id,
            user_id,
            slot_index,
            species,
            source_submission_id,
            source_verified_at,
            float(growth_points),
            source_verified_at,  # planted_at ~ verified time for explainability
            now,
        ),
    )
    return ft_id


def plant_forest_tree_from_catalog_pick(
    conn: sqlite3.Connection,
    *,
    user_id: str,
    fruit_key: str,
    initial_growth_points: float = 0.0,
    grid_slots: int = FOREST_GRID_SLOTS,
) -> tuple[str | None, str]:
    """
    从 Harvest Food 图鉴在空位种一棵树（写入 forest_trees，与回收种植的树同一套成长逻辑）。
    返回 (新树 id, 错误信息)；成功时错误信息为空字符串。
    """
    key = str(fruit_key).strip().lower()
    if key not in CATALOG_FRUIT_SPECIES:
        return None, "无效的水果类型。"
    slot_index = _forest_next_available_slot(conn, user_id, max_slots=int(grid_slots))
    if slot_index is None:
        return None, f"森林格子已满（最多 {int(grid_slots)} 棵），请先收获或移除树木后再从图鉴种植。"

    now = datetime.now(timezone.utc).isoformat()
    ft_id = new_id("ft")
    label_zh = CATALOG_FRUIT_LABELS_ZH.get(key, key)
    custom_name = f"{label_zh}（图鉴）"

    conn.execute(
        """
        INSERT INTO forest_trees
            (id, user_id, slot_index, species, custom_name, source_submission_id, source_verified_at,
             growth_points, reward_claimed, planted_at, updated_at)
        VALUES (?, ?, ?, ?, ?, NULL, NULL, ?, 0, ?, ?)
        """,
        (
            ft_id,
            user_id,
            slot_index,
            key,
            custom_name,
            float(initial_growth_points),
            now,
            now,
        ),
    )
    return ft_id, ""


@atomic_write
def water_forest_tree(
    conn: sqlite3.Connection,
    *,
    user_id: str,
    forest_tree_id: str,
    spend_drops: float,
) -> None:
    if spend_drops <= 0:
        return
    coeffs = load_coefficients(conn)
    balance = get_user_drops_balance(conn, user_id)
    if balance < spend_drops:
        raise ValueError("Insufficient water drops.")

    tree = conn.execute(
        """
        SELECT * FROM forest_trees
        WHERE id = ? AND user_id = ?
        """,
        (forest_tree_id, user_id),
    ).fetchone()
    if not tree:
        raise ValueError("Forest tree not found.")
    if int(tree["reward_claimed"]) == 1:
        # Allow watering only before harvest for MVP economy sanity.
        return

    now = datetime.now(timezone.utc).isoformat()
    watering_id = new_id("water")
    conn.execute(
        """
        INSERT INTO drops_ledger (user_id, delta_drops, reason, related_watering_id, created_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (user_id, -float(spend_drops), "forest_tree_water_spend", watering_id, now),
    )

    growth_mult, _ = get_active_growth_multiplier(conn, user_id)
    growth_delta = float(spend_drops) * float(coeffs.drops_to_growth_points_rate) * float(growth_mult)
    new_growth_points = float(tree["growth_points"]) + growth_delta
    conn.execute(
        """
        UPDATE forest_trees
        SET growth_points = ?, updated_at = ?
        WHERE id = ? AND user_id = ?
        """,
        (new_growth_points, now, forest_tree_id, user_id),
    )


@atomic_write
def harvest_forest_tree_if_ready(
    conn: sqlite3.Connection,
    *,
    user_id: str,
    forest_tree_id: str,
) -> bool:
    coeffs = load_coefficients(conn)
    tree = conn.execute(
        """
        SELECT * FROM forest_trees
        WHERE id = ? AND user_id = ?
        """,
        (forest_tree_id, user_id),
    ).fetchone()
    if not tree:
        raise ValueError("Forest tree not found.")

    if int(tree["reward_claimed"]) == 1:
        return False

    growth_points = float(tree["growth_points"])
    _, _, _, harvestable = get_tree_stage_info(coeffs, growth_points)
    if not harvestable:
        return False

    now = datetime.now(timezone.utc).isoformat()
    conn.execute(
        """
        INSERT INTO harvest_token_ledger
            (user_id, delta_tokens, reason, related_tree_id, created_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (user_id, float(coeffs.harvest_tokens_per_tree), "forest_tree_harvest", forest_tree_id, now),
    )
    conn.execute(
        """
        UPDATE forest_trees
        SET reward_claimed = 1,
            reward_claimed_at = ?,
            updated_at = ?
        WHERE id = ? AND user_id = ?
        """,
        (now, now, forest_tree_id, user_id),
    )
    return True


def get_user_forest_trees(conn: sqlite3.Connection, user_id: str) -> list[sqlite3.Row]:
    return conn.execute(
        """
        SELECT *
        FROM forest_trees
        WHERE user_id = ?
        ORDER BY slot_index ASC
        """,
        (user_id,),
    ).fetchall()


def rename_forest_tree(
    conn: sqlite3.Connection,
    *,
    user_id: str,
    forest_tree_id: str,
    custom_name: str,
) -> None:
    cleaned = (custom_name or "").strip()[:32]
    conn.execute(
        """
        UPDATE forest_trees
        SET custom_name = ?, updated_at = ?
        WHERE id = ? AND user_id = ?
        """,
        (cleaned if cleaned else None, datetime.now(timezone.utc).isoformat(), forest_tree_id, user_id),
    )
    conn.commit()


def remove_forest_tree(
    conn: sqlite3.Connection,
    *,
    user_id: str,
    forest_tree_id: str,
) -> None:
    conn.execute(
        "DELETE FROM forest_trees WHERE id = ? AND user_id = ?",
        (forest_tree_id, user_id),
    )
    conn.commit()


def get_today_surprise_claim_count(conn: sqlite3.Connection, user_id: str) -> int:
    day_key = datetime.now(timezone.utc).date().isoformat()
    row = conn.execute(
        """
        SELECT COUNT(*) as c
        FROM forest_surprise_claims
        WHERE user_id = ? AND day_key = ?
        """,
        (user_id, day_key),
    ).fetchone()
    return int(row["c"])


def claim_forest_surprise(
    conn: sqlite3.Connection,
    *,
    user_id: str,
    surprise_uid: str,
    surprise_type: str,
    reward_points: float,
    daily_limit: int = 3,
) -> bool:
    """
    Claim one surprise reward.
    Returns True when claim succeeds, False when rejected (daily limit or duplicate).
    """
    day_key = datetime.now(timezone.utc).date().isoformat()
    already = conn.execute(
        """
        SELECT 1
        FROM forest_surprise_claims
        WHERE user_id = ? AND day_key = ? AND surprise_uid = ?
        LIMIT 1
        """,
        (user_id, day_key, surprise_uid),
    ).fetchone()
    if already:
        return False

    cnt = get_today_surprise_claim_count(conn, user_id)
    if cnt >= daily_limit:
        return False

    reward = max(0.0, float(reward_points))
    now = datetime.now(timezone.utc).isoformat()
    conn.execute(
        """
        INSERT INTO forest_surprise_claims
            (id, user_id, day_key, surprise_uid, surprise_type, reward_points, claimed_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (new_id("sur"), user_id, day_key, surprise_uid, surprise_type, reward, now),
    )
    if reward > 0:
        conn.execute(
            """
            INSERT INTO points_ledger (user_id, delta_points, reason, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, reward, f"forest_surprise_{surprise_type}", now),
        )

    # Rainbow surprise grants 1-hour growth x2 buff.
    if surprise_type == "rainbow":
        starts_at = now
        expires_at = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
        existing = conn.execute(
            """
            SELECT id FROM forest_user_buffs
            WHERE user_id = ? AND buff_type = ?
            LIMIT 1
            """,
            (user_id, "growth_x2"),
        ).fetchone()
        if existing:
            conn.execute(
                """
                UPDATE forest_user_buffs
                SET multiplier = ?, source = ?, starts_at = ?, expires_at = ?, updated_at = ?
                WHERE id = ?
                """,
                (2.0, "rainbow_surprise", starts_at, expires_at, now, existing["id"]),
            )
        else:
            conn.execute(
                """
                INSERT INTO forest_user_buffs
                    (id, user_id, buff_type, multiplier, source, starts_at, expires_at, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (new_id("buff"), user_id, "growth_x2", 2.0, "rainbow_surprise", starts_at, expires_at, now, now),
            )
    conn.commit()
    return True


def get_active_growth_multiplier(conn: sqlite3.Connection, user_id: str) -> tuple[float, Optional[str]]:
    """
    Returns (multiplier, expires_at_iso_or_none) for active growth buff.
    """
    now = datetime.now(timezone.utc).isoformat()
    row = conn.execute(
        """
        SELECT multiplier, expires_at
        FROM forest_user_buffs
        WHERE user_id = ?
          AND buff_type = 'growth_x2'
          AND expires_at > ?
        ORDER BY expires_at DESC
        LIMIT 1
        """,
        (user_id, now),
    ).fetchone()
    if not row:
        return 1.0, None
    return float(row["multiplier"]), str(row["expires_at"])


def water_tree(
    conn: sqlite3.Connection,
    *,
    user_id: str,
    spend_drops: float,
) -> None:
    if spend_drops <= 0:
        return
    coeffs = load_coefficients(conn)
    tree = get_or_create_user_tree(conn, user_id)
    balance = get_user_drops_balance(conn, user_id)
    if balance < spend_drops:
        raise ValueError("Insufficient water drops.")

    now = datetime.now(timezone.utc).isoformat()
    watering_id = new_id("water")
    # Deduct drops
    conn.execute(
        """
        INSERT INTO drops_ledger (user_id, delta_drops, reason, related_watering_id, created_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (user_id, -float(spend_drops), "watering_spend", watering_id, now),
    )
    # Update tree progress
    conn.execute(
        """
        UPDATE orchard_trees
        SET progress_drops = progress_drops + ?, updated_at = ?, stage_index = ?
        WHERE id = ?
        """,
        (
            float(spend_drops),
            now,
            get_tree_stage_info(coeffs, float(tree["progress_drops"]) + float(spend_drops))[0],
            tree["id"],
        ),
    )
    conn.commit()


def harvest_tree_if_ready(
    conn: sqlite3.Connection,
    *,
    user_id: str,
) -> bool:
    coeffs = load_coefficients(conn)
    tree = get_or_create_user_tree(conn, user_id)
    progress = float(tree["progress_drops"])
    _, _, final_t, harvestable = get_tree_stage_info(coeffs, progress)
    if not harvestable:
        return False

    now = datetime.now(timezone.utc).isoformat()
    # Credit harvest tokens
    conn.execute(
        """
        INSERT INTO harvest_token_ledger (user_id, delta_tokens, reason, related_tree_id, created_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (user_id, float(coeffs.harvest_tokens_per_tree), "tree_harvest", tree["id"], now),
    )
    # Reset tree for next cycle (keep harvested_count)
    conn.execute(
        """
        UPDATE orchard_trees
        SET progress_drops = 0,
            stage_index = 0,
            harvested_count = harvested_count + 1,
            planted_at = ?,
            updated_at = ?
        WHERE id = ?
        """,
        (now, now, tree["id"]),
    )
    conn.commit()
    return True

def _week_start_for_ts_iso(ts_iso: str) -> str:
    # SQLite stores ISO timestamps as strings; parse robustly for MVP.
    dt = datetime.fromisoformat(ts_iso.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return week_start_iso(dt)


def get_user_verified_week_set(conn: sqlite3.Connection, user_id: str) -> set[str]:
    rows = conn.execute(
        """
        SELECT DISTINCT recycling_submissions.verified_at as verified_at
        FROM recycling_submissions
        WHERE recycling_submissions.user_id = ?
          AND recycling_submissions.status = ?
          AND recycling_submissions.verified_at IS NOT NULL
        """,
        (user_id, STATUSES.SUBMISSION_VERIFIED),
    ).fetchall()
    out: set[str] = set()
    for r in rows:
        if r["verified_at"]:
            out.add(_week_start_for_ts_iso(r["verified_at"]))
    return out


def calc_streak_weeks(
    conn: sqlite3.Connection, user_id: str, current_week_start: str
) -> int:
    weeks = get_user_verified_week_set(conn, user_id)
    if current_week_start not in weeks:
        return 0
    # count consecutive weeks going backwards from current_week_start
    streak = 0
    dt = datetime.fromisoformat(current_week_start).replace(tzinfo=timezone.utc)
    for i in range(200):  # safe bound for MVP
        wk = (dt - (i * timedelta(days=7))).date().isoformat()
        if wk in weeks:
            streak += 1
        else:
            break
    return streak


def get_community_week_total_kg(
    conn: sqlite3.Connection, community_id: str, week_start: str
) -> float:
    # Compute time range in UTC for the given week_start (Monday 00:00).
    range_start = week_start + "T00:00:00+00:00"
    dt_start = datetime.fromisoformat(week_start).replace(tzinfo=timezone.utc)
    dt_end = dt_start + timedelta(days=7)
    range_end = dt_end.isoformat()
    rows2 = conn.execute(
        """
        SELECT COALESCE(SUM(rsi.quantity_kg_equivalent), 0) as total_kg
        FROM recycling_submissions rs
        JOIN recycling_submission_items rsi ON rsi.submission_id = rs.id
        WHERE rs.community_id = ?
          AND rs.status = ?
          AND rs.verified_at >= ?
          AND rs.verified_at < ?
        """,
        (community_id, STATUSES.SUBMISSION_VERIFIED, range_start, range_end),
    ).fetchone()
    return float(rows2["total_kg"])


@dataclass(frozen=True)
class WasteLineInput:
    waste_type: str
    kg: float
    count: int


@atomic_write
def create_pending_submission(
    conn: sqlite3.Connection,
    *,
    user_id: str,
    community_id: str,
    items: Iterable[WasteLineInput],
) -> str:
    coeffs = load_coefficients(conn)

    submission_id = new_id("sub")
    submitted_at = datetime.now(timezone.utc).isoformat()
    conn.execute(
        """
        INSERT INTO recycling_submissions (id, user_id, community_id, status, submitted_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (submission_id, user_id, community_id, STATUSES.SUBMISSION_PENDING, submitted_at),
    )

    for it in items:
        qty_kg = calc_item_equivalent_kg(
            SubmissionItemInput(waste_type=it.waste_type, kg=it.kg, count=it.count),
            coeffs,
        )
        item_res = calc_item_points_and_trees(
            SubmissionItemInput(waste_type=it.waste_type, kg=it.kg, count=it.count),
            coeffs,
        )
        conn.execute(
            """
            INSERT INTO recycling_submission_items
                (submission_id, waste_type, kg, count, quantity_kg_equivalent, points_awarded)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (submission_id, it.waste_type, it.kg, it.count, qty_kg, item_res.points_awarded),
        )
    return submission_id


@atomic_write
def verify_submission(
    conn: sqlite3.Connection,
    *,
    submission_id: str,
    verified_by: str,
) -> bool:
    coeffs = load_coefficients(conn)

    sub = conn.execute(
        "SELECT * FROM recycling_submissions WHERE id = ?",
        (submission_id,),
    ).fetchone()
    if not sub:
        raise ValueError(f"Submission not found: {submission_id}")
    if sub["status"] != STATUSES.SUBMISSION_PENDING:
        return False

    user_id = sub["user_id"]
    community_id = sub["community_id"]
    verified_at = datetime.now(timezone.utc).isoformat()

    # Totals from items
    items = conn.execute(
        """
        SELECT waste_type, quantity_kg_equivalent, points_awarded
        FROM recycling_submission_items
        WHERE submission_id = ?
        """,
        (submission_id,),
    ).fetchall()
    points_immediate = sum(float(r["points_awarded"]) for r in items)
    qty_kg_total = sum(float(r["quantity_kg_equivalent"]) for r in items)

    week_start = week_start_iso(datetime.fromisoformat(verified_at).replace(tzinfo=timezone.utc))

    # Streak weeks (we include this submission by updating status before streak calc).
    conn.execute(
        """
        UPDATE recycling_submissions
        SET status = ?, verified_at = ?, verified_by = ?
        WHERE id = ? AND status = ?
        """,
        (STATUSES.SUBMISSION_VERIFIED, verified_at, verified_by, submission_id, STATUSES.SUBMISSION_PENDING),
    )

    # Streak bonus
    streak_weeks = calc_streak_weeks(conn, user_id, week_start)
    streak_bonus_points = 0.0
    if streak_weeks >= coeffs.streak_min_weeks:
        streak_bonus_points = points_immediate * coeffs.streak_bonus_rate

    # Community bonus
    community_total_kg = get_community_week_total_kg(conn, community_id, week_start)
    community_bonus_points = 0.0
    if community_total_kg >= coeffs.community_weekly_threshold_kg:
        community_bonus_points = qty_kg_total * coeffs.community_points_per_kg

    # Ledger entries
    conn.execute(
        """
        INSERT INTO points_ledger (user_id, delta_points, reason, related_submission_id, created_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (user_id, points_immediate, "submission_verified_base", submission_id, verified_at),
    )
    if streak_bonus_points > 0:
        conn.execute(
            """
            INSERT INTO points_ledger (user_id, delta_points, reason, related_submission_id, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (user_id, streak_bonus_points, "streak_bonus", submission_id, verified_at),
        )
    if community_bonus_points > 0:
        conn.execute(
            """
            INSERT INTO points_ledger (user_id, delta_points, reason, related_submission_id, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (user_id, community_bonus_points, "community_bonus", submission_id, verified_at),
        )

    # Tree contributions record (per item)
    for r in items:
        waste_type = r["waste_type"]
        qty_kg = float(r["quantity_kg_equivalent"])
        trees = qty_kg * coeffs.tree_per_kg_by_waste_type.get(waste_type, 0.0)
        conn.execute(
            """
            INSERT INTO tree_contributions
                (user_id, community_id, submission_id, waste_type, quantity_kg_equivalent, trees_equivalent, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                community_id,
                submission_id,
                waste_type,
                qty_kg,
                trees,
                verified_at,
            ),
        )

    # Water drops ledger (recycling -> drops)
    drops_total = 0.0
    for r in items:
        waste_type = r["waste_type"]
        qty_kg = float(r["quantity_kg_equivalent"])
        drops_total += qty_kg * coeffs.drops_per_kg_by_waste_type.get(waste_type, 0.0)
    if drops_total > 0:
        conn.execute(
            """
            INSERT INTO drops_ledger (user_id, delta_drops, reason, related_submission_id, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (user_id, drops_total, "recycling_verified_drops", submission_id, verified_at),
        )
        # Ensure user has a tree instance (single-tree MVP; used by optional 3D/legacy visuals).
        get_or_create_user_tree(conn, user_id)

    # Forest growth system:
    # One verified recycling submission -> one new forest tree seedling.
    if items:
        dominant_row = max(items, key=lambda r: float(r["quantity_kg_equivalent"]) if r["quantity_kg_equivalent"] is not None else 0.0)
        dominant_waste_type = dominant_row["waste_type"]
        species = _forest_species_from_waste_type(str(dominant_waste_type))
        total_points_awarded = float(points_immediate) + float(streak_bonus_points) + float(community_bonus_points)
        plant_forest_tree_from_submission(
            conn,
            user_id=user_id,
            species=species,
            growth_points=total_points_awarded,
            source_submission_id=submission_id,
            source_verified_at=verified_at,
        )
    return True


@atomic_write
def reject_submission(
    conn: sqlite3.Connection,
    *,
    submission_id: str,
    verified_by: str,
    reason: str,
) -> bool:
    updated = conn.execute(
        """
        UPDATE recycling_submissions
        SET status = ?, verified_at = ?, verified_by = ?, rejected_reason = ?
        WHERE id = ? AND status = ?
        """,
        (STATUSES.SUBMISSION_REJECTED, datetime.now(timezone.utc).isoformat(), verified_by, reason, submission_id, STATUSES.SUBMISSION_PENDING),
    )
    return updated.rowcount == 1


@atomic_write
def create_redemption_order(
    conn: sqlite3.Connection,
    *,
    user_id: str,
    product_id: str,
    quantity: int,
) -> str:
    if type(quantity) is not int or quantity <= 0:
        raise ValueError("Quantity must be a positive integer")
    product = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    if not product or product["status"] != "active":
        raise ValueError("Product not available")
    if product["stock"] is not None and int(product["stock"]) < quantity:
        raise ValueError("Insufficient stock")

    cost_points = float(product["point_cost"]) * quantity
    cost_tokens = float(product["harvest_token_cost"]) * quantity

    # Orchard-first: require harvest tokens for tangible goods; points remain supported.
    token_balance = get_user_harvest_token_balance(conn, user_id)
    if cost_tokens > 0 and token_balance < cost_tokens:
        raise ValueError("Insufficient harvest tokens (from tree harvest).")
    point_balance = get_user_balance(conn, user_id)
    if cost_points > 0 and point_balance < cost_points:
        raise ValueError("Insufficient points.")

    order_id = new_id("ord")
    now = datetime.now(timezone.utc).isoformat()
    conn.execute(
        """
        INSERT INTO redemption_orders
            (id, user_id, product_id, quantity, total_points, total_harvest_tokens, status, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            order_id,
            user_id,
            product_id,
            quantity,
            cost_points,
            cost_tokens,
            STATUSES.ORDER_PROCESSING,
            now,
            now,
        ),
    )

    # Stock decrement (if applicable)
    if product["stock"] is not None:
        conn.execute(
            "UPDATE products SET stock = stock - ? WHERE id = ?",
            (quantity, product_id),
        )

    # Deduct points and/or harvest tokens immediately at order creation
    if cost_points > 0:
        conn.execute(
            """
            INSERT INTO points_ledger (user_id, delta_points, reason, related_order_id, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                user_id,
                -cost_points,
                "shop_redemption_deduct_points",
                order_id,
                now,
            ),
        )
    if cost_tokens > 0:
        conn.execute(
            """
            INSERT INTO harvest_token_ledger (user_id, delta_tokens, reason, related_order_id, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                user_id,
                -cost_tokens,
                "shop_redemption_deduct_tokens",
                order_id,
                now,
            ),
        )

    return order_id


@atomic_write
def update_order_status(
    conn: sqlite3.Connection,
    *,
    order_id: str,
    new_status: str,
    staff_user_id: str,
) -> None:
    order = conn.execute("SELECT * FROM redemption_orders WHERE id = ?", (order_id,)).fetchone()
    if not order:
        raise ValueError("Order not found")

    now = datetime.now(timezone.utc).isoformat()
    current_status = order["status"]
    if current_status in (STATUSES.ORDER_CANCELLED, STATUSES.ORDER_COMPLETED):
        return

    conn.execute(
        """
        UPDATE redemption_orders
        SET status = ?, fulfilled_by = ?, updated_at = ?
        WHERE id = ?
        """,
        (new_status, staff_user_id, now, order_id),
    )

    # If cancelled: refund points and restock
    if new_status == STATUSES.ORDER_CANCELLED and current_status != STATUSES.ORDER_CANCELLED:
        refund_points = float(order["total_points"])
        refund_tokens = float(order["total_harvest_tokens"]) if "total_harvest_tokens" in order.keys() else 0.0
        user_id = order["user_id"]
        if refund_points > 0:
            conn.execute(
                """
                INSERT INTO points_ledger (user_id, delta_points, reason, related_order_id, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (user_id, refund_points, "shop_redemption_refund_points", order_id, now),
            )
        if refund_tokens > 0:
            conn.execute(
                """
                INSERT INTO harvest_token_ledger (user_id, delta_tokens, reason, related_order_id, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (user_id, refund_tokens, "shop_redemption_refund_tokens", order_id, now),
            )
        # restock
        product_id = order["product_id"]
        conn.execute(
            "UPDATE products SET stock = stock + ? WHERE id = ?",
            (int(order["quantity"]), product_id),
        )



def create_pickup_demand(
    conn: sqlite3.Connection,
    *,
    user_id: str,
    community_id: str,
    waste_types: list[str],
    estimated_quantities: list[float],
    preferred_time_slots: list[str],
    need_truck: bool,
    need_on_site_pickup: bool,
    will_generate_points: bool,
    notes: str,
) -> str:
    demand_id = new_id("dem")
    now = datetime.now(timezone.utc).isoformat()
    conn.execute(
        """
        INSERT INTO pickup_demands (
            id, user_id, community_id,
            waste_types_json, estimated_quantities_json, preferred_time_slots_json,
            need_truck, need_on_site_pickup, will_generate_points,
            notes, status, created_at, updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            demand_id,
            user_id,
            community_id,
            json.dumps(waste_types, ensure_ascii=False),
            json.dumps(estimated_quantities),
            json.dumps(preferred_time_slots, ensure_ascii=False),
            1 if need_truck else 0,
            1 if need_on_site_pickup else 0,
            1 if will_generate_points else 0,
            notes or None,
            STATUSES.DEMAND_SUBMITTED,
            now,
            now,
        ),
    )
    conn.commit()
    return demand_id


def approve_and_schedule_demand(
    conn: sqlite3.Connection,
    *,
    demand_id: str,
    staff_user_id: str,
    scheduled_time_iso: str,
) -> None:
    now = datetime.now(timezone.utc).isoformat()
    demand = conn.execute("SELECT * FROM pickup_demands WHERE id = ?", (demand_id,)).fetchone()
    if not demand:
        raise ValueError("Demand not found")
    if demand["status"] != STATUSES.DEMAND_SUBMITTED:
        return

    conn.execute(
        "UPDATE pickup_demands SET status = ?, scheduled_at = ?, updated_at = ? WHERE id = ?",
        (STATUSES.DEMAND_SCHEDULED, scheduled_time_iso, now, demand_id),
    )
    schedule_id = new_id("sch")
    conn.execute(
        """
        INSERT INTO pickup_schedule (id, demand_id, staff_user_id, scheduled_time, status)
        VALUES (?, ?, ?, ?, ?)
        """,
        (schedule_id, demand_id, staff_user_id, scheduled_time_iso, STATUSES.SCHEDULE_SCHEDULED),
    )
    conn.commit()


@atomic_write
def complete_pickup_schedule(
    conn: sqlite3.Connection,
    *,
    schedule_id: str,
    staff_user_id: str,
    actual_quantities: list[float],
    waste_types: list[str],
    completion_note: str,
) -> None:
    coeffs = load_coefficients(conn)
    schedule = conn.execute("SELECT * FROM pickup_schedule WHERE id = ?", (schedule_id,)).fetchone()
    if not schedule:
        raise ValueError("Schedule not found")
    if schedule["status"] == STATUSES.SCHEDULE_COMPLETED:
        return

    demand = conn.execute("SELECT * FROM pickup_demands WHERE id = ?", (schedule["demand_id"],)).fetchone()
    if not demand:
        raise ValueError("Demand not found")
    now = datetime.now(timezone.utc).isoformat()

    # Mark schedule completed
    conn.execute(
        """
        UPDATE pickup_schedule
        SET status = ?, completed_at = ?, actual_items_json = ?, completion_note = ?
        WHERE id = ?
        """,
        (
            STATUSES.SCHEDULE_COMPLETED,
            now,
            json.dumps({"waste_types": waste_types, "actual_quantities": actual_quantities}, ensure_ascii=False),
            completion_note or None,
            schedule_id,
        ),
    )

    # Update demand completed
    conn.execute(
        """
        UPDATE pickup_demands
        SET status = ?, updated_at = ?
        WHERE id = ?
        """,
        (STATUSES.DEMAND_COMPLETED, now, demand["id"]),
    )

    # If will_generate_points, create a verified recycling submission for the resident
    if int(demand["will_generate_points"]) == 1:
        user_id = demand["user_id"]
        community_id = demand["community_id"]
        items = []
        for waste_type, qty in zip(waste_types, actual_quantities):
            items.append(WasteLineInput(waste_type=waste_type, kg=float(qty), count=0))

        submission_id = create_pending_submission(
            conn,
            user_id=user_id,
            community_id=community_id,
            items=items,
        )
        verify_submission(
            conn,
            submission_id=submission_id,
            verified_by=staff_user_id,
        )



def set_user_avatar_data_uri(conn: sqlite3.Connection, user_id: str, data_uri: str | None) -> None:
    """Store avatar as data URI (data:image/...;base64,...). Pass None to clear."""
    conn.execute("UPDATE users SET avatar_data_uri = ? WHERE id = ?", (data_uri, user_id))
    conn.commit()


def set_resident_community(conn: sqlite3.Connection, user_id: str, community_id: str) -> None:
    """Update the resident's community and keep orchard tree row in sync."""
    conn.execute("UPDATE users SET community_id = ? WHERE id = ?", (community_id, user_id))
    conn.execute(
        "UPDATE orchard_trees SET community_id = ? WHERE user_id = ?",
        (community_id, user_id),
    )
    conn.commit()
