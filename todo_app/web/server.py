"""Zero-dependency local HTTP server and JSON REST API for Focus To-Do."""

from __future__ import annotations

import json
import mimetypes
import re
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, Optional, Tuple
from urllib.parse import parse_qs, unquote, urlparse

from ..database import DEFAULT_LIST_COLORS, TodoDatabase
from ..date_utils import today_iso, validate_due_date
from ..models import Priority

STATIC_DIR = Path(__file__).resolve().parent / "static"

_TASK_ID_RE = re.compile(r"^/api/tasks/(\d+)$")
_TASK_TOGGLE_RE = re.compile(r"^/api/tasks/(\d+)/toggle$")
_LIST_ID_RE = re.compile(r"^/api/lists/(\d+)$")
_VALID_VIEWS = {"inbox", "today", "upcoming", "all", "completed", "list"}
_VALID_SORTS = {"smart", "due_date", "priority", "title", "newest"}
_VALID_THEMES = {"light", "dark"}
_HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")


class TodoHTTPServer(ThreadingHTTPServer):
    """ThreadingHTTPServer carrying a shared TodoDatabase instance."""

    allow_reuse_address = True
    daemon_threads = True

    def __init__(
        self,
        server_address: Tuple[str, int],
        db: TodoDatabase,
        *,
        quiet: bool = False,
    ) -> None:
        self.db = db
        self.quiet = quiet
        super().__init__(server_address, TodoRequestHandler)


class TodoRequestHandler(BaseHTTPRequestHandler):
    """Serves the local SPA frontend and REST API backed by SQLite."""

    server: TodoHTTPServer  # type: ignore[assignment]

    @property
    def db(self) -> TodoDatabase:
        return self.server.db

    @property
    def quiet(self) -> bool:
        return bool(getattr(self.server, "quiet", False))

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        if not self.quiet:
            super().log_message(format, *args)

    # ------------------------------------------------------------------
    # Response / request helpers
    # ------------------------------------------------------------------

    def _send_json(self, payload: Dict[str, Any], status: int = HTTPStatus.OK) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_error_json(self, message: str, status: int = HTTPStatus.BAD_REQUEST) -> None:
        self._send_json({"error": message}, status=status)

    def _read_json_body(self) -> Dict[str, Any]:
        length_header = self.headers.get("Content-Length")
        if not length_header:
            return {}
        try:
            length = int(length_header)
        except ValueError as exc:
            raise ValueError("Invalid Content-Length header.") from exc
        if length < 0 or length > 2 * 1024 * 1024:
            raise ValueError("Request payload size is out of bounds.")
        raw = self.rfile.read(length) if length > 0 else b""
        if not raw.strip():
            return {}
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError("Request body must be valid JSON.") from exc
        if not isinstance(data, dict):
            raise ValueError("JSON body must be an object.")
        return data

    def _serve_static(self, rel_path: str) -> None:
        clean = unquote(rel_path).lstrip("/")
        if not clean:
            clean = "index.html"
        target = (STATIC_DIR / clean).resolve()
        try:
            target.relative_to(STATIC_DIR.resolve())
        except ValueError:
            self._send_error_json("Forbidden path.", HTTPStatus.FORBIDDEN)
            return

        if not target.is_file():
            self._send_error_json("File not found.", HTTPStatus.NOT_FOUND)
            return

        content_type, _ = mimetypes.guess_type(str(target))
        if content_type is None:
            content_type = "application/octet-stream"
        if content_type.startswith(("text/", "application/javascript", "application/json")):
            content_type = f"{content_type}; charset=utf-8"

        data = target.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(data)

    # ------------------------------------------------------------------
    # Parsing helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _parse_bool(value: Any, default: bool = False) -> bool:
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            return value.strip().lower() in ("1", "true", "yes", "on")
        if isinstance(value, int):
            return value != 0
        return default

    @staticmethod
    def _parse_optional_int(value: Any, field_name: str) -> Optional[int]:
        if value is None or value == "":
            return None
        if isinstance(value, bool):
            raise ValueError(f"Invalid integer for '{field_name}'.")
        try:
            return int(value)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Invalid integer for '{field_name}'.") from exc

    @staticmethod
    def _validate_color(color: Any, default: str = DEFAULT_LIST_COLORS[0]) -> str:
        if color is None or str(color).strip() == "":
            return default
        text = str(color).strip()
        if not _HEX_COLOR_RE.match(text):
            raise ValueError("Color must be a 6-digit hex code like #3B82F6.")
        return text.upper()

    # ------------------------------------------------------------------
    # HTTP method dispatchers
    # ------------------------------------------------------------------

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/" or path == "/index.html":
            self._serve_static("index.html")
            return
        if path.startswith("/static/"):
            self._serve_static(path[len("/static/"):])
            return
        if path == "/favicon.ico":
            self.send_response(HTTPStatus.NO_CONTENT)
            self.end_headers()
            return

        if not path.startswith("/api/"):
            # Fallback to SPA index for clean local browser routing
            self._serve_static("index.html")
            return

        try:
            self._handle_api_get(path, parse_qs(parsed.query))
        except ValueError as exc:
            self._send_error_json(str(exc), HTTPStatus.BAD_REQUEST)
        except Exception as exc:  # pragma: no cover - defensive guard
            self._send_error_json(f"Internal server error: {exc}", HTTPStatus.INTERNAL_SERVER_ERROR)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        try:
            body = self._read_json_body()
            self._handle_api_post(path, body)
        except ValueError as exc:
            self._send_error_json(str(exc), HTTPStatus.BAD_REQUEST)
        except Exception as exc:  # pragma: no cover
            self._send_error_json(f"Internal server error: {exc}", HTTPStatus.INTERNAL_SERVER_ERROR)

    def do_PATCH(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        try:
            body = self._read_json_body()
            self._handle_api_patch(path, body)
        except ValueError as exc:
            self._send_error_json(str(exc), HTTPStatus.BAD_REQUEST)
        except Exception as exc:  # pragma: no cover
            self._send_error_json(f"Internal server error: {exc}", HTTPStatus.INTERNAL_SERVER_ERROR)

    def do_PUT(self) -> None:
        self.do_PATCH()

    def do_DELETE(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        try:
            self._handle_api_delete(path)
        except ValueError as exc:
            self._send_error_json(str(exc), HTTPStatus.BAD_REQUEST)
        except Exception as exc:  # pragma: no cover
            self._send_error_json(f"Internal server error: {exc}", HTTPStatus.INTERNAL_SERVER_ERROR)

    # ------------------------------------------------------------------
    # API Handlers
    # ------------------------------------------------------------------

    def _handle_api_get(self, path: str, qs: Dict[str, list[str]]) -> None:
        db = self.db

        if path == "/api/health":
            self._send_json({"status": "ok", "today": today_iso()})
            return

        if path == "/api/bootstrap":
            theme = db.get_setting("theme", "light")
            if theme not in _VALID_THEMES:
                theme = "light"
            self._send_json(
                {
                    "lists": [item.to_dict() for item in db.get_lists()],
                    "counts": db.get_counts(),
                    "settings": {"theme": theme},
                    "colors": DEFAULT_LIST_COLORS,
                    "today": today_iso(),
                }
            )
            return

        if path == "/api/settings":
            theme = db.get_setting("theme", "light")
            self._send_json({"theme": theme if theme in _VALID_THEMES else "light"})
            return

        if path == "/api/lists":
            self._send_json(
                {
                    "lists": [item.to_dict() for item in db.get_lists()],
                    "counts": db.get_counts(),
                    "colors": DEFAULT_LIST_COLORS,
                }
            )
            return

        if path == "/api/tasks":
            view = (qs.get("view", ["today"])[0] or "today").strip().lower()
            if view not in _VALID_VIEWS:
                view = "all"
            list_id = self._parse_optional_int(qs.get("list_id", [None])[0], "list_id")
            search = qs.get("search", [""])[0] or ""
            prio_raw = qs.get("priority", [""])[0]
            priority_filter: Optional[Priority] = None
            if prio_raw and prio_raw.strip().lower() not in ("all", "any", ""):
                priority_filter = Priority.from_value(prio_raw)
            sort_by = (qs.get("sort_by", ["smart"])[0] or "smart").strip().lower()
            if sort_by not in _VALID_SORTS:
                sort_by = "smart"
            show_completed = self._parse_bool(qs.get("show_completed", ["false"])[0], False)

            tasks = db.get_tasks(
                view,
                list_id=list_id,
                search=search,
                priority_filter=priority_filter,
                show_completed=show_completed,
                sort_by=sort_by,
            )
            self._send_json(
                {
                    "tasks": [task.to_dict() for task in tasks],
                    "counts": db.get_counts(),
                    "today": today_iso(),
                }
            )
            return

        m_task = _TASK_ID_RE.match(path)
        if m_task:
            task = db.get_task(int(m_task.group(1)))
            if task is None:
                self._send_error_json("Task not found.", HTTPStatus.NOT_FOUND)
                return
            self._send_json({"task": task.to_dict()})
            return

        self._send_error_json("API endpoint not found.", HTTPStatus.NOT_FOUND)

    def _handle_api_post(self, path: str, body: Dict[str, Any]) -> None:
        db = self.db

        if path == "/api/tasks":
            title = str(body.get("title", "")).strip()
            if not title:
                raise ValueError("Task title cannot be empty.")
            notes = str(body.get("notes", "") or "")
            priority = Priority.from_value(body.get("priority", Priority.MEDIUM))
            due_raw = body.get("due_date")
            valid, due_iso, err = validate_due_date(None if due_raw is None else str(due_raw))
            if not valid:
                raise ValueError(err)
            list_id = self._parse_optional_int(body.get("list_id"), "list_id")
            task = db.create_task(
                title=title,
                notes=notes,
                priority=priority,
                due_date=due_iso,
                list_id=list_id,
            )
            self._send_json({"task": task.to_dict(), "counts": db.get_counts()}, HTTPStatus.CREATED)
            return

        m_toggle = _TASK_TOGGLE_RE.match(path)
        if m_toggle:
            task = db.toggle_task(int(m_toggle.group(1)))
            if task is None:
                self._send_error_json("Task not found.", HTTPStatus.NOT_FOUND)
                return
            self._send_json({"task": task.to_dict(), "counts": db.get_counts()})
            return

        if path == "/api/tasks/clear-completed":
            cleared = db.clear_completed()
            self._send_json({"cleared": cleared, "counts": db.get_counts()})
            return

        if path == "/api/lists":
            name = str(body.get("name", "")).strip()
            color = self._validate_color(body.get("color"))
            project = db.create_list(name=name, color=color)
            self._send_json(
                {
                    "list": project.to_dict(),
                    "lists": [item.to_dict() for item in db.get_lists()],
                    "counts": db.get_counts(),
                },
                HTTPStatus.CREATED,
            )
            return

        self._send_error_json("API endpoint not found.", HTTPStatus.NOT_FOUND)

    def _handle_api_patch(self, path: str, body: Dict[str, Any]) -> None:
        db = self.db

        m_task = _TASK_ID_RE.match(path)
        if m_task:
            task_id = int(m_task.group(1))
            kwargs: Dict[str, Any] = {}
            if "title" in body:
                kwargs["title"] = str(body["title"])
            if "notes" in body:
                kwargs["notes"] = str(body["notes"] or "")
            if "priority" in body:
                kwargs["priority"] = Priority.from_value(body["priority"])
            if "due_date" in body:
                raw_due = body["due_date"]
                valid, due_iso, err = validate_due_date(None if raw_due is None else str(raw_due))
                if not valid:
                    raise ValueError(err)
                kwargs["due_date"] = due_iso
            if "list_id" in body:
                kwargs["list_id"] = self._parse_optional_int(body["list_id"], "list_id")
            if "completed" in body:
                kwargs["completed"] = self._parse_bool(body["completed"])

            task = db.update_task(task_id, **kwargs)
            if task is None:
                self._send_error_json("Task not found.", HTTPStatus.NOT_FOUND)
                return
            self._send_json({"task": task.to_dict(), "counts": db.get_counts()})
            return

        m_list = _LIST_ID_RE.match(path)
        if m_list:
            list_id = int(m_list.group(1))
            existing = db.get_list(list_id)
            if existing is None:
                self._send_error_json("Project not found.", HTTPStatus.NOT_FOUND)
                return
            name = str(body.get("name", existing.name))
            color = self._validate_color(body.get("color", existing.color), default=existing.color)
            updated = db.update_list(list_id, name=name, color=color)
            self._send_json(
                {
                    "list": updated.to_dict() if updated else None,
                    "lists": [item.to_dict() for item in db.get_lists()],
                    "counts": db.get_counts(),
                }
            )
            return

        if path == "/api/settings":
            theme = str(body.get("theme", "")).strip().lower()
            if theme not in _VALID_THEMES:
                raise ValueError("Theme must be 'light' or 'dark'.")
            db.set_setting("theme", theme)
            self._send_json({"theme": theme})
            return

        self._send_error_json("API endpoint not found.", HTTPStatus.NOT_FOUND)

    def _handle_api_delete(self, path: str) -> None:
        db = self.db

        if path == "/api/tasks/completed":
            cleared = db.clear_completed()
            self._send_json({"cleared": cleared, "counts": db.get_counts()})
            return

        m_task = _TASK_ID_RE.match(path)
        if m_task:
            deleted = db.delete_task(int(m_task.group(1)))
            if not deleted:
                self._send_error_json("Task not found.", HTTPStatus.NOT_FOUND)
                return
            self._send_json({"deleted": True, "counts": db.get_counts()})
            return

        m_list = _LIST_ID_RE.match(path)
        if m_list:
            deleted = db.delete_list(int(m_list.group(1)))
            if not deleted:
                self._send_error_json("Project not found.", HTTPStatus.NOT_FOUND)
                return
            self._send_json(
                {
                    "deleted": True,
                    "lists": [item.to_dict() for item in db.get_lists()],
                    "counts": db.get_counts(),
                }
            )
            return

        self._send_error_json("API endpoint not found.", HTTPStatus.NOT_FOUND)


def create_server(
    host: str = "127.0.0.1",
    port: int = 8765,
    db: Optional[TodoDatabase] = None,
    *,
    quiet: bool = False,
) -> TodoHTTPServer:
    """Create a configured Focus To-Do local HTTP server."""
    database = db if db is not None else TodoDatabase()
    return TodoHTTPServer((host, port), database, quiet=quiet)
