"""Persistent projects and edits stored in SQLite (stdlib only)."""
from __future__ import annotations

import json
import os
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


@dataclass(frozen=True)
class Project:
    id: int
    name: str
    media_path: str
    created_at: str


@dataclass(frozen=True)
class Edit:
    id: int
    project_id: int
    kind: str
    payload: dict
    created_at: str


def default_db_path() -> Path:
    base = os.environ.get("AIVE_DATA_DIR")
    root = Path(base) if base else Path.home() / ".ai-video-editor"
    return root / "projects.db"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class ProjectStore:
    """Small SQLite-backed store for projects and their edits."""

    def __init__(self, db_path: str | Path | None = None) -> None:
        self.db_path = Path(db_path) if db_path else default_db_path()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _init(self) -> None:
        with closing(self._connect()) as conn, conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS projects (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    media_path TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS edits (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
                    kind TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )

    @staticmethod
    def _project(row: sqlite3.Row) -> Project:
        return Project(row["id"], row["name"], row["media_path"], row["created_at"])

    def create_project(self, name: str, media_path: str) -> Project:
        created = _now()
        with closing(self._connect()) as conn, conn:
            cur = conn.execute(
                "INSERT INTO projects (name, media_path, created_at) VALUES (?, ?, ?)",
                (name, media_path, created),
            )
            return Project(int(cur.lastrowid), name, media_path, created)

    def list_projects(self) -> list[Project]:
        with closing(self._connect()) as conn:
            rows = conn.execute("SELECT * FROM projects ORDER BY id DESC").fetchall()
        return [self._project(row) for row in rows]

    def get_project(self, project_id: int) -> Project | None:
        with closing(self._connect()) as conn:
            row = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
        return self._project(row) if row else None

    def add_edit(self, project_id: int, kind: str, payload: dict) -> Edit:
        created = _now()
        with closing(self._connect()) as conn, conn:
            cur = conn.execute(
                "INSERT INTO edits (project_id, kind, payload, created_at) VALUES (?, ?, ?, ?)",
                (project_id, kind, json.dumps(payload, ensure_ascii=False), created),
            )
            return Edit(int(cur.lastrowid), project_id, kind, payload, created)

    def list_edits(self, project_id: int) -> list[Edit]:
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT * FROM edits WHERE project_id = ? ORDER BY id", (project_id,)
            ).fetchall()
        return [
            Edit(r["id"], r["project_id"], r["kind"], json.loads(r["payload"]), r["created_at"])
            for r in rows
        ]
