from __future__ import annotations

import json
import sqlite3
from typing import Optional

from .coefficients import Coefficients


def load_coefficients(conn: sqlite3.Connection) -> Coefficients:
    row = conn.execute(
        "SELECT json FROM app_coefficients ORDER BY updated_at DESC LIMIT 1"
    ).fetchone()
    if not row:
        return Coefficients.default()
    raw = json.loads(row["json"])
    return Coefficients.from_json_dict(raw)


def update_coefficients(conn: sqlite3.Connection, coeffs: Coefficients) -> None:
    payload = json.dumps(coeffs.to_json_dict(), ensure_ascii=False)
    conn.execute(
        "INSERT INTO app_coefficients (json, updated_at) VALUES (?, datetime('now'))",
        (payload,),
    )
