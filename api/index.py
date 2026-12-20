"""Vercel Python serverless entrypoint for the Focus To-Do web application."""

from __future__ import annotations

import sys
import threading
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

# Ensure the repository root is importable when invoked by Vercel's runtime.
_ROOT_DIR = Path(__file__).resolve().parent.parent
if str(_ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(_ROOT_DIR))

from todo_app.database import TodoDatabase
from todo_app.web.server import TodoRequestHandler

_DB_LOCK = threading.Lock()
_DB_INSTANCE: Optional[TodoDatabase] = None


def _get_db() -> TodoDatabase:
    """Lazily initialize a shared TodoDatabase for the warm serverless instance."""
    global _DB_INSTANCE
    if _DB_INSTANCE is None:
        with _DB_LOCK:
            if _DB_INSTANCE is None:
                _DB_INSTANCE = TodoDatabase()
    return _DB_INSTANCE


class handler(TodoRequestHandler):
    """Vercel BaseHTTPRequestHandler entrypoint serving the SPA UI and REST API."""

    @property
    def db(self) -> TodoDatabase:
        return _get_db()

    @property
    def quiet(self) -> bool:
        return True

    def do_GET(self) -> None:
        if urlparse(self.path).path in ("/api/index", "/api/index.py"):
            self._serve_static("index.html")
            return
        super().do_GET()
