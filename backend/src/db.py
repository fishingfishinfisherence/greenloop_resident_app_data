from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional
from uuid import uuid4

from .coefficients import Coefficients


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _ensure_parent_dir(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


@dataclass(frozen=True)
class AppStatus:
    # Recycling submissions
    SUBMISSION_PENDING: str = "pending_verification"
    SUBMISSION_VERIFIED: str = "verified"
    SUBMISSION_REJECTED: str = "rejected"

    # Redemption orders
    ORDER_PROCESSING: str = "processing"
    ORDER_READY: str = "ready_to_pickup"
    ORDER_SHIPPED: str = "shipped"
    ORDER_COMPLETED: str = "completed"
    ORDER_CANCELLED: str = "cancelled"

    # Pickup demand
    DEMAND_SUBMITTED: str = "submitted"
    DEMAND_APPROVED: str = "approved"
    DEMAND_REJECTED: str = "rejected"
    DEMAND_SCHEDULED: str = "scheduled"
    DEMAND_COMPLETED: str = "completed"

    # Pickup schedule
    SCHEDULE_SCHEDULED: str = "scheduled"
    SCHEDULE_COMPLETED: str = "completed"


STATUSES = AppStatus()


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex}"


def open_db(db_path: Path) -> sqlite3.Connection:
    _ensure_parent_dir(db_path)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: Path) -> None:
    conn = open_db(db_path)
    try:
        schema_sql = """
        CREATE TABLE IF NOT EXISTS communities (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            role TEXT NOT NULL,
            display_name TEXT NOT NULL,
            community_id TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (community_id) REFERENCES communities(id)
        );

        CREATE TABLE IF NOT EXISTS app_coefficients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            json TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS products (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            description TEXT,
            image_url TEXT,
            point_cost REAL NOT NULL,
            harvest_token_cost REAL NOT NULL DEFAULT 0,
            stock INTEGER,
            status TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS redemption_orders (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            product_id TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            total_points REAL NOT NULL,
            total_harvest_tokens REAL NOT NULL DEFAULT 0,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            fulfilled_by TEXT,
            fulfillment_note TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (product_id) REFERENCES products(id)
        );

        CREATE TABLE IF NOT EXISTS recycling_submissions (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            community_id TEXT,
            status TEXT NOT NULL,
            submitted_at TEXT NOT NULL,
            verified_at TEXT,
            verified_by TEXT,
            rejected_reason TEXT,
            admin_note TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (community_id) REFERENCES communities(id)
        );

        CREATE TABLE IF NOT EXISTS recycling_submission_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            submission_id TEXT NOT NULL,
            waste_type TEXT NOT NULL,
            kg REAL NOT NULL DEFAULT 0,
            count INTEGER NOT NULL DEFAULT 0,
            quantity_kg_equivalent REAL NOT NULL,
            points_awarded REAL NOT NULL,
            FOREIGN KEY (submission_id) REFERENCES recycling_submissions(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS points_ledger (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            delta_points REAL NOT NULL,
            reason TEXT NOT NULL,
            related_submission_id TEXT,
            related_order_id TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (related_submission_id) REFERENCES recycling_submissions(id),
            FOREIGN KEY (related_order_id) REFERENCES redemption_orders(id)
        );

        CREATE TABLE IF NOT EXISTS drops_ledger (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            delta_drops REAL NOT NULL,
            reason TEXT NOT NULL,
            related_submission_id TEXT,
            related_watering_id TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (related_submission_id) REFERENCES recycling_submissions(id)
        );

        CREATE TABLE IF NOT EXISTS orchard_trees (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            community_id TEXT,
            tree_name TEXT NOT NULL,
            stage_index INTEGER NOT NULL DEFAULT 0,
            progress_drops REAL NOT NULL DEFAULT 0,
            planted_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            harvested_count INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (community_id) REFERENCES communities(id)
        );

        CREATE TABLE IF NOT EXISTS forest_trees (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            slot_index INTEGER NOT NULL,
            species TEXT NOT NULL,
            custom_name TEXT,
            source_submission_id TEXT,
            source_verified_at TEXT,
            growth_points REAL NOT NULL DEFAULT 0,
            reward_claimed INTEGER NOT NULL DEFAULT 0,
            reward_claimed_at TEXT,
            planted_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id),
            UNIQUE (user_id, slot_index)
        );

        CREATE TABLE IF NOT EXISTS forest_surprise_claims (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            day_key TEXT NOT NULL,
            surprise_uid TEXT NOT NULL,
            surprise_type TEXT NOT NULL,
            reward_points REAL NOT NULL,
            claimed_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id),
            UNIQUE (user_id, day_key, surprise_uid)
        );

        CREATE TABLE IF NOT EXISTS forest_user_buffs (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            buff_type TEXT NOT NULL,
            multiplier REAL NOT NULL,
            source TEXT,
            starts_at TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id),
            UNIQUE (user_id, buff_type)
        );

        CREATE TABLE IF NOT EXISTS harvest_token_ledger (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            delta_tokens REAL NOT NULL,
            reason TEXT NOT NULL,
            related_tree_id TEXT,
            related_order_id TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (related_order_id) REFERENCES redemption_orders(id)
        );

        CREATE TABLE IF NOT EXISTS tree_contributions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            community_id TEXT,
            submission_id TEXT,
            waste_type TEXT NOT NULL,
            quantity_kg_equivalent REAL NOT NULL,
            trees_equivalent REAL NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (community_id) REFERENCES communities(id)
        );

        CREATE TABLE IF NOT EXISTS pickup_demands (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            community_id TEXT,
            waste_types_json TEXT NOT NULL,
            estimated_quantities_json TEXT NOT NULL,
            preferred_time_slots_json TEXT,
            need_truck INTEGER NOT NULL DEFAULT 0,
            need_on_site_pickup INTEGER NOT NULL DEFAULT 0,
            will_generate_points INTEGER NOT NULL DEFAULT 1,
            notes TEXT,
            status TEXT NOT NULL,
            admin_note TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            scheduled_at TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (community_id) REFERENCES communities(id)
        );

        CREATE TABLE IF NOT EXISTS pickup_schedule (
            id TEXT PRIMARY KEY,
            demand_id TEXT NOT NULL,
            staff_user_id TEXT,
            scheduled_time TEXT NOT NULL,
            status TEXT NOT NULL,
            completed_at TEXT,
            actual_items_json TEXT,
            completion_note TEXT,
            FOREIGN KEY (demand_id) REFERENCES pickup_demands(id) ON DELETE CASCADE,
            FOREIGN KEY (staff_user_id) REFERENCES users(id)
        );
        """

        conn.executescript(schema_sql)
        conn.commit()

        # Lightweight migrations for existing DBs (SQLite doesn't support IF NOT EXISTS for columns).
        _try_add_column(conn, "products", "harvest_token_cost REAL NOT NULL DEFAULT 0")
        _try_add_column(conn, "redemption_orders", "total_harvest_tokens REAL NOT NULL DEFAULT 0")
        _try_add_column(conn, "forest_trees", "custom_name TEXT")

        for col in (
            "country TEXT",
            "province TEXT",
            "city TEXT",
            "district TEXT",
            "street TEXT",
            "compound TEXT",
        ):
            _try_add_column(conn, "communities", col)

        _try_add_column(conn, "users", "avatar_data_uri TEXT")

        seed_defaults(conn)
        conn.commit()
    finally:
        conn.close()


def seed_defaults(conn: sqlite3.Connection) -> None:
    # Communities
    existing = conn.execute("SELECT COUNT(*) as c FROM communities").fetchone()["c"]
    if existing == 0:
        conn.execute(
            "INSERT INTO communities (id, name) VALUES (?, ?)",
            ("community_demo", "Demo Community"),
        )

    # Users
    existing_users = conn.execute("SELECT COUNT(*) as c FROM users").fetchone()["c"]
    if existing_users == 0:
        now = utc_now_iso()
        rows = [
            ("u_resident_1", "resident", "Resident A", "community_demo"),
            ("u_resident_2", "resident", "Resident B", "community_demo"),
            ("u_admin_1", "community_admin", "Community Admin", "community_demo"),
            ("u_staff_1", "pickup_staff", "Pickup Staff", "community_demo"),
            ("u_partner_1", "partner_shop", "Partner Shop", "community_demo"),
        ]
        conn.executemany(
            "INSERT INTO users (id, role, display_name, community_id, created_at) VALUES (?, ?, ?, ?, ?)",
            [(r[0], r[1], r[2], r[3], now) for r in rows],
        )

    # Default coefficients
    coeff_exists = conn.execute("SELECT COUNT(*) as c FROM app_coefficients").fetchone()["c"]
    if coeff_exists == 0:
        coeff = Coefficients.default()
        conn.execute(
            "INSERT INTO app_coefficients (json, updated_at) VALUES (?, ?)",
            (json.dumps(coeff.to_json_dict(), ensure_ascii=False), utc_now_iso()),
        )

    # Default products
    products_exists = conn.execute("SELECT COUNT(*) as c FROM products").fetchone()["c"]
    if products_exists == 0:
        products = [
            # For orchard mechanism: prefer redeeming with harvest tokens (tree harvest),
            # while still keeping point_cost for compatibility.
            ("p1", "Daily Supplies Voucher", "Example reward item", None, 120, 1, 100, "active"),
            ("p2", "Transit Voucher", "Example reward item", None, 200, 2, 60, "active"),
            ("p3", "Reusable Eco Bag", "Example reward item", None, 80, 1, 200, "active"),
            ("p4", "Small Appliance", "Example high-value reward", None, 800, 6, 10, "active"),
        ]
        conn.executemany(
            "INSERT INTO products (id, name, description, image_url, point_cost, harvest_token_cost, stock, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            products,
        )

    # Seed orchard tree for existing users (single-tree MVP)
    tree_exists = conn.execute("SELECT COUNT(*) as c FROM orchard_trees").fetchone()["c"]
    if tree_exists == 0:
        now = utc_now_iso()
        users = conn.execute("SELECT id, community_id FROM users WHERE role = 'resident'").fetchall()
        rows = [
            (new_id("tree"), u["id"], u["community_id"], "Community Tree", 0, 0.0, now, now, 0)
            for u in users
        ]
        conn.executemany(
            """
            INSERT INTO orchard_trees
                (id, user_id, community_id, tree_name, stage_index, progress_drops, planted_at, updated_at, harvested_count)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )

    # Seed forest trees for the multi-tree MVP.
    # For demo UX we create one starter seed in slot 0 per resident.
    forest_exists = conn.execute("SELECT COUNT(*) as c FROM forest_trees").fetchone()["c"]
    if forest_exists == 0:
        now = utc_now_iso()
        residents = conn.execute("SELECT id FROM users WHERE role = 'resident'").fetchall()
        rows = []
        for r in residents:
            rows.append(
                (
                    new_id("ft"),
                    r["id"],
                    0,
                    "oak",
                    None,
                    None,
                    0.0,
                    0,
                    None,
                    now,
                    now,
                )
            )
        conn.executemany(
            """
            INSERT INTO forest_trees
                (id, user_id, slot_index, species, source_submission_id, source_verified_at,
                 growth_points, reward_claimed, reward_claimed_at, planted_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )

    seed_geo_communities(conn)

    # An existing ledger (including a spent balance) has already been initialized.
    now = utc_now_iso()
    for table, column, initial in (("drops_ledger", "delta_drops", 300.0),
                                    ("points_ledger", "delta_points", 100.0)):
        conn.execute(
            f"""INSERT INTO {table} (user_id, {column}, reason, created_at)
                SELECT u.id, ?, 'welcome_bonus', ? FROM users u
                WHERE u.role = 'resident' AND NOT EXISTS (
                    SELECT 1 FROM {table} l WHERE l.user_id = u.id
                )""",
            (initial, now),
        )


def seed_geo_communities(conn: sqlite3.Connection) -> None:
    """Insert leaf communities from demo geography tree (idempotent)."""
    from .geo_communities import iter_geo_leaves

    for path, cid, name in iter_geo_leaves():
        if conn.execute("SELECT 1 FROM communities WHERE id = ?", (cid,)).fetchone():
            continue
        conn.execute(
            """
            INSERT INTO communities (id, name, country, province, city, district, street, compound)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (cid, name, path[0], path[1], path[2], path[3], path[4], path[5]),
        )


def _try_add_column(conn: sqlite3.Connection, table: str, column_def: str) -> None:
    try:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column_def}")
        conn.commit()
    except Exception:
        # Column likely already exists.
        pass
