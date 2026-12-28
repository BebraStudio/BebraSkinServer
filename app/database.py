from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.config import DATABASE_PATH


def _connect() -> sqlite3.Connection:
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database() -> None:
    with _connect() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS skins (
                player_uuid TEXT PRIMARY KEY,
                model TEXT NOT NULL CHECK (model IN ('classic', 'slim')),
                revision INTEGER NOT NULL DEFAULT 1,
                sha256 TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )


def get_skin(player_uuid: str) -> dict[str, Any] | None:
    with _connect() as connection:
        row = connection.execute(
            """
            SELECT player_uuid, model, revision, sha256, updated_at
            FROM skins
            WHERE player_uuid = ?
            """,
            (player_uuid,),
        ).fetchone()
    return dict(row) if row else None


def save_skin(player_uuid: str, model: str, sha256: str) -> dict[str, Any]:
    now = datetime.now(timezone.utc).isoformat()
    with _connect() as connection:
        current = connection.execute(
            "SELECT revision FROM skins WHERE player_uuid = ?",
            (player_uuid,),
        ).fetchone()
        revision = (current["revision"] + 1) if current else 1

        connection.execute(
            """
            INSERT INTO skins (player_uuid, model, revision, sha256, updated_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(player_uuid) DO UPDATE SET
                model = excluded.model,
                revision = excluded.revision,
                sha256 = excluded.sha256,
                updated_at = excluded.updated_at
            """,
            (player_uuid, model, revision, sha256, now),
        )

    result = get_skin(player_uuid)
    assert result is not None
    return result
