"""Thread-safe SQLite persistence layer for the Focus To-Do application."""

from __future__ import annotations

import os
import sqlite3
import tempfile
import threading
from datetime import date, datetime
from pathlib import Path
from typing import Dict, List, Optional

from .date_utils import today_iso
from .models import Priority, ProjectList, Task

DEFAULT_LIST_COLORS = [
    "#3B82F6",  # Blue
    "#10B981",  # Emerald
    "#8B5CF6",  # Violet
    "#F59E0B",  # Amber
    "#EF4444",  # Red
    "#EC4899",  # Pink
    "#06B6D4",  # Cyan
    "#6366F1",  # Indigo
]


def default_db_path() -> Path:
    """Return the local SQLite database path (honors TODO_DB_PATH env override).

    On Vercel's read-only serverless filesystem (VERCEL env set), falls back to
    the writable ephemeral temp directory (/tmp/todo.db) so the app does not
    crash on startup. Data stored there is ephemeral and does not persist across
    cold starts or separate function instances.
    """
    env_path = os.environ.get("TODO_DB_PATH", "").strip()
    if env_path:
        path = Path(env_path)
        if str(path) != ":memory:":
            path.parent.mkdir(parents=True, exist_ok=True)
        return path

    if os.environ.get("VERCEL"):
        return Path(tempfile.gettempdir()) / "todo.db"

    base_dir = Path(__file__).resolve().parent.parent / "data"
    base_dir.mkdir(parents=True, exist_ok=True)
    return base_dir / "todo.db"


class TodoDatabase:
    """Manages local SQLite storage for projects/lists, tasks, and app preferences."""

    def __init__(self, db_path: Optional[Path | str] = None) -> None:
        self.db_path = Path(db_path) if db_path is not None else default_db_path()
        if str(self.db_path) != ":memory:":
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        with self._lock:
            self.conn.execute("PRAGMA foreign_keys = ON;")
            if str(self.db_path) != ":memory:":
                self.conn.execute("PRAGMA journal_mode = WAL;")
            self._init_schema()
            self._seed_defaults_if_empty()

    def close(self) -> None:
        with self._lock:
            self.conn.close()

    def _now(self) -> str:
        return datetime.now().isoformat(timespec="seconds")

    def _init_schema(self) -> None:
        with self._lock, self.conn:
            self.conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS lists (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    color TEXT NOT NULL DEFAULT '#3B82F6',
                    position INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    notes TEXT NOT NULL DEFAULT '',
                    priority INTEGER NOT NULL DEFAULT 2,
                    due_date TEXT,
                    list_id INTEGER,
                    completed INTEGER NOT NULL DEFAULT 0,
                    completed_at TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (list_id) REFERENCES lists(id) ON DELETE SET NULL
                );

                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_tasks_list_id ON tasks(list_id);
                CREATE INDEX IF NOT EXISTS idx_tasks_due_date ON tasks(due_date);
                CREATE INDEX IF NOT EXISTS idx_tasks_completed ON tasks(completed);
                """
            )

    def _seed_defaults_if_empty(self) -> None:
        """Seed starter project lists on first launch only."""
        initialized = self.get_setting("initialized")
        if initialized == "1":
            return

        now = self._now()
        starter_lists = [
            ("Personal", "#10B981", 0),
            ("Work", "#3B82F6", 1),
            ("Errands", "#F59E0B", 2),
        ]
        with self._lock, self.conn:
            for name, color, pos in starter_lists:
                self.conn.execute(
                    "INSERT OR IGNORE INTO lists (name, color, position, created_at) VALUES (?, ?, ?, ?)",
                    (name, color, pos, now),
                )
            self.conn.execute(
                "INSERT OR REPLACE INTO settings (key, value) VALUES ('initialized', '1')"
            )

    # ------------------------------------------------------------------
    # Settings
    # ------------------------------------------------------------------

    def get_setting(self, key: str, default: str = "") -> str:
        with self._lock:
            row = self.conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
            return str(row["value"]) if row else default

    def set_setting(self, key: str, value: str) -> None:
        with self._lock, self.conn:
            self.conn.execute(
                "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
                (key, value),
            )

    # ------------------------------------------------------------------
    # Project / Category Lists
    # ------------------------------------------------------------------

    def get_lists(self) -> List[ProjectList]:
        with self._lock:
            rows = self.conn.execute(
                "SELECT id, name, color, position, created_at FROM lists ORDER BY position ASC, name COLLATE NOCASE ASC"
            ).fetchall()
            return [
                ProjectList(
                    id=row["id"],
                    name=row["name"],
                    color=row["color"],
                    position=row["position"],
                    created_at=row["created_at"],
                )
                for row in rows
            ]

    def get_list(self, list_id: int) -> Optional[ProjectList]:
        with self._lock:
            row = self.conn.execute(
                "SELECT id, name, color, position, created_at FROM lists WHERE id = ?",
                (list_id,),
            ).fetchone()
            if not row:
                return None
            return ProjectList(
                id=row["id"],
                name=row["name"],
                color=row["color"],
                position=row["position"],
                created_at=row["created_at"],
            )

    def create_list(self, name: str, color: str = "#3B82F6") -> ProjectList:
        clean_name = name.strip()
        if not clean_name:
            raise ValueError("Project name cannot be empty.")

        with self._lock:
            max_pos_row = self.conn.execute(
                "SELECT COALESCE(MAX(position), -1) AS max_pos FROM lists"
            ).fetchone()
            next_pos = int(max_pos_row["max_pos"]) + 1
            now = self._now()

            try:
                with self.conn:
                    cur = self.conn.execute(
                        "INSERT INTO lists (name, color, position, created_at) VALUES (?, ?, ?, ?)",
                        (clean_name, color, next_pos, now),
                    )
            except sqlite3.IntegrityError as exc:
                raise ValueError(f"A project named '{clean_name}' already exists.") from exc

            return ProjectList(
                id=int(cur.lastrowid),
                name=clean_name,
                color=color,
                position=next_pos,
                created_at=now,
            )

    def update_list(self, list_id: int, name: str, color: str) -> Optional[ProjectList]:
        clean_name = name.strip()
        if not clean_name:
            raise ValueError("Project name cannot be empty.")
        with self._lock:
            existing = self.get_list(list_id)
            if existing is None:
                return None
            try:
                with self.conn:
                    self.conn.execute(
                        "UPDATE lists SET name = ?, color = ? WHERE id = ?",
                        (clean_name, color, list_id),
                    )
            except sqlite3.IntegrityError as exc:
                raise ValueError(f"A project named '{clean_name}' already exists.") from exc
            return self.get_list(list_id)

    def delete_list(self, list_id: int) -> bool:
        """Delete a project list. Tasks in that list safely move to Inbox (list_id = NULL)."""
        with self._lock, self.conn:
            cur = self.conn.execute("DELETE FROM lists WHERE id = ?", (list_id,))
            return cur.rowcount > 0

    # ------------------------------------------------------------------
    # Tasks
    # ------------------------------------------------------------------

    def _row_to_task(self, row: sqlite3.Row) -> Task:
        return Task(
            id=row["id"],
            title=row["title"],
            notes=row["notes"] or "",
            priority=Priority(row["priority"]),
            due_date=row["due_date"],
            list_id=row["list_id"],
            completed=bool(row["completed"]),
            completed_at=row["completed_at"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            list_name=row["list_name"],
            list_color=row["list_color"],
        )

    def get_task(self, task_id: int) -> Optional[Task]:
        with self._lock:
            row = self.conn.execute(
                """
                SELECT t.*, l.name AS list_name, l.color AS list_color
                FROM tasks t
                LEFT JOIN lists l ON t.list_id = l.id
                WHERE t.id = ?
                """,
                (task_id,),
            ).fetchone()
            return self._row_to_task(row) if row else None

    def create_task(
        self,
        title: str,
        notes: str = "",
        priority: Priority = Priority.MEDIUM,
        due_date: Optional[str] = None,
        list_id: Optional[int] = None,
    ) -> Task:
        clean_title = title.strip()
        if not clean_title:
            raise ValueError("Task title cannot be empty.")

        with self._lock:
            if list_id is not None and self.get_list(list_id) is None:
                raise ValueError("Selected project does not exist.")
            now = self._now()
            with self.conn:
                cur = self.conn.execute(
                    """
                    INSERT INTO tasks (title, notes, priority, due_date, list_id, completed, completed_at, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, 0, NULL, ?, ?)
                    """,
                    (clean_title, notes.strip(), int(priority), due_date, list_id, now, now),
                )
            task = self.get_task(int(cur.lastrowid))
            assert task is not None
            return task

    def update_task(
        self,
        task_id: int,
        *,
        title: Optional[str] = None,
        notes: Optional[str] = None,
        priority: Optional[Priority] = None,
        due_date: Optional[str] = ...,  # type: ignore[assignment]
        list_id: Optional[int] = ...,  # type: ignore[assignment]
        completed: Optional[bool] = None,
    ) -> Optional[Task]:
        with self._lock:
            existing = self.get_task(task_id)
            if existing is None:
                return None

            new_title = existing.title if title is None else title.strip()
            if not new_title:
                raise ValueError("Task title cannot be empty.")

            new_notes = existing.notes if notes is None else notes
            new_priority = existing.priority if priority is None else priority
            new_due = existing.due_date if due_date is ... else due_date
            new_list_id = existing.list_id if list_id is ... else list_id

            if new_list_id is not None and self.get_list(new_list_id) is None:
                raise ValueError("Selected project does not exist.")

            now = self._now()
            new_completed = existing.completed if completed is None else bool(completed)
            if completed is None:
                new_completed_at = existing.completed_at
            elif new_completed and not existing.completed:
                new_completed_at = now
            elif not new_completed:
                new_completed_at = None
            else:
                new_completed_at = existing.completed_at

            with self.conn:
                self.conn.execute(
                    """
                    UPDATE tasks
                    SET title = ?, notes = ?, priority = ?, due_date = ?, list_id = ?,
                        completed = ?, completed_at = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        new_title,
                        new_notes,
                        int(new_priority),
                        new_due,
                        new_list_id,
                        1 if new_completed else 0,
                        new_completed_at,
                        now,
                        task_id,
                    ),
                )
            return self.get_task(task_id)

    def toggle_task(self, task_id: int) -> Optional[Task]:
        with self._lock:
            existing = self.get_task(task_id)
            if existing is None:
                return None
            return self.update_task(task_id, completed=not existing.completed)

    def delete_task(self, task_id: int) -> bool:
        with self._lock, self.conn:
            cur = self.conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            return cur.rowcount > 0

    def clear_completed(self) -> int:
        with self._lock, self.conn:
            cur = self.conn.execute("DELETE FROM tasks WHERE completed = 1")
            return cur.rowcount

    # ------------------------------------------------------------------
    # Queries & Smart Views
    # ------------------------------------------------------------------

    def get_tasks(
        self,
        view: str = "inbox",
        *,
        list_id: Optional[int] = None,
        search: str = "",
        priority_filter: Optional[Priority] = None,
        show_completed: bool = False,
        sort_by: str = "smart",
        today: Optional[date] = None,
    ) -> List[Task]:
        """Fetch tasks for a smart view or custom project list."""
        today_str = today_iso(today)
        clauses: List[str] = []
        params: List[object] = []

        if view == "inbox":
            clauses.append("t.list_id IS NULL")
            if not show_completed:
                clauses.append("t.completed = 0")
        elif view == "today":
            if show_completed:
                clauses.append(
                    "((t.completed = 0 AND t.due_date IS NOT NULL AND t.due_date <= ?) "
                    "OR (t.completed = 1 AND t.due_date = ?))"
                )
                params.extend([today_str, today_str])
            else:
                clauses.append("t.completed = 0 AND t.due_date IS NOT NULL AND t.due_date <= ?")
                params.append(today_str)
        elif view == "upcoming":
            clauses.append("t.due_date IS NOT NULL AND t.due_date > ?")
            params.append(today_str)
            if not show_completed:
                clauses.append("t.completed = 0")
        elif view == "completed":
            clauses.append("t.completed = 1")
        elif view == "list" and list_id is not None:
            clauses.append("t.list_id = ?")
            params.append(list_id)
            if not show_completed:
                clauses.append("t.completed = 0")
        else:  # 'all'
            if not show_completed:
                clauses.append("t.completed = 0")

        if priority_filter is not None:
            clauses.append("t.priority = ?")
            params.append(int(priority_filter))

        if search.strip():
            pattern = f"%{search.strip()}%"
            clauses.append("(t.title LIKE ? OR t.notes LIKE ? OR COALESCE(l.name, 'Inbox') LIKE ?)")
            params.extend([pattern, pattern, pattern])

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

        if view == "completed":
            order_sql = "ORDER BY t.completed_at DESC, t.updated_at DESC"
        elif sort_by == "priority":
            order_sql = (
                "ORDER BY t.completed ASC, t.priority DESC, "
                "CASE WHEN t.due_date IS NULL THEN 1 ELSE 0 END ASC, t.due_date ASC, t.id DESC"
            )
        elif sort_by == "due_date":
            order_sql = (
                "ORDER BY t.completed ASC, "
                "CASE WHEN t.due_date IS NULL THEN 1 ELSE 0 END ASC, t.due_date ASC, t.priority DESC, t.id DESC"
            )
        elif sort_by == "title":
            order_sql = "ORDER BY t.completed ASC, t.title COLLATE NOCASE ASC"
        elif sort_by == "newest":
            order_sql = "ORDER BY t.completed ASC, t.created_at DESC, t.id DESC"
        else:  # 'smart'
            order_sql = (
                "ORDER BY t.completed ASC, "
                "CASE WHEN t.due_date IS NOT NULL AND t.due_date < ? THEN 0 "
                "     WHEN t.due_date = ? THEN 1 "
                "     WHEN t.due_date IS NOT NULL THEN 2 "
                "     ELSE 3 END ASC, "
                "t.due_date ASC, t.priority DESC, t.id DESC"
            )
            params.extend([today_str, today_str])

        sql = f"""
            SELECT t.*, l.name AS list_name, l.color AS list_color
            FROM tasks t
            LEFT JOIN lists l ON t.list_id = l.id
            {where_sql}
            {order_sql}
        """
        with self._lock:
            rows = self.conn.execute(sql, params).fetchall()
            return [self._row_to_task(row) for row in rows]

    def get_counts(self, today: Optional[date] = None) -> Dict[str, int]:
        """Return task badge counts for smart views and each project list."""
        today_str = today_iso(today)
        counts: Dict[str, int] = {}

        with self._lock:
            counts["inbox"] = self.conn.execute(
                "SELECT COUNT(*) FROM tasks WHERE completed = 0 AND list_id IS NULL"
            ).fetchone()[0]
            counts["today"] = self.conn.execute(
                "SELECT COUNT(*) FROM tasks WHERE completed = 0 AND due_date IS NOT NULL AND due_date <= ?",
                (today_str,),
            ).fetchone()[0]
            counts["upcoming"] = self.conn.execute(
                "SELECT COUNT(*) FROM tasks WHERE completed = 0 AND due_date IS NOT NULL AND due_date > ?",
                (today_str,),
            ).fetchone()[0]
            counts["all"] = self.conn.execute(
                "SELECT COUNT(*) FROM tasks WHERE completed = 0"
            ).fetchone()[0]
            counts["completed"] = self.conn.execute(
                "SELECT COUNT(*) FROM tasks WHERE completed = 1"
            ).fetchone()[0]
            counts["overdue"] = self.conn.execute(
                "SELECT COUNT(*) FROM tasks WHERE completed = 0 AND due_date IS NOT NULL AND due_date < ?",
                (today_str,),
            ).fetchone()[0]

            list_rows = self.conn.execute(
                "SELECT list_id, COUNT(*) AS cnt FROM tasks WHERE completed = 0 AND list_id IS NOT NULL GROUP BY list_id"
            ).fetchall()
            for row in list_rows:
                counts[f"list:{row['list_id']}"] = int(row["cnt"])

        return counts
