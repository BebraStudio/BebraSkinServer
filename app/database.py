from __future__ import annotations

import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from typing import Any

from app.config import DATABASE_PATH


def _connect() -> sqlite3.Connection:
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA busy_timeout = 10000")
    return connection


def initialize_database() -> None:
    with closing(_connect()) as connection:
        with connection:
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
    with closing(_connect()) as connection:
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
    with closing(_connect()) as connection:
        with connection:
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
