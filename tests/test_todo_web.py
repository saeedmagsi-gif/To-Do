"""Automated unit and HTTP API integration tests for Focus To-Do Web."""

from __future__ import annotations

import http.client
import json
import os
import tempfile
import threading
import unittest
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any, Dict, Tuple
from unittest.mock import patch

import api.index as vercel_entry
from todo_app.database import TodoDatabase, default_db_path
from todo_app.date_utils import (
    format_due_date,
    is_due_today,
    is_overdue,
    is_upcoming,
    offset_iso,
    today_iso,
    validate_due_date,
)
from todo_app.models import Priority
from todo_app.web.server import create_server


class DateUtilsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.today = date(2026, 12, 20)

    def test_validate_due_date(self) -> None:
        self.assertEqual(validate_due_date(""), (True, None, ""))
        self.assertEqual(validate_due_date("2026-12-25"), (True, "2026-12-25", ""))
        valid, val, err = validate_due_date("not-a-date")
        self.assertFalse(valid)
        self.assertIsNone(val)
        self.assertTrue(bool(err))

    def test_classification_and_formatting(self) -> None:
        self.assertTrue(is_overdue("2026-12-19", completed=False, today=self.today))
        self.assertFalse(is_overdue("2026-12-19", completed=True, today=self.today))
        self.assertTrue(is_due_today("2026-12-20", today=self.today))
        self.assertTrue(is_upcoming("2026-12-21", today=self.today))

        self.assertEqual(format_due_date("2026-12-19", today=self.today), ("Yesterday", "overdue"))
        self.assertEqual(format_due_date("2026-12-20", today=self.today), ("Today", "today"))
        self.assertEqual(format_due_date("2026-12-21", today=self.today), ("Tomorrow", "soon"))
        self.assertEqual(format_due_date(None, today=self.today), ("", "none"))


class DatabaseTests(unittest.TestCase):
    def setUp(self) -> None:
        self.today = date(2026, 12, 20)
        self.db = TodoDatabase(":memory:")

    def tearDown(self) -> None:
        self.db.close()

    def test_starter_projects_seeded(self) -> None:
        names = [p.name for p in self.db.get_lists()]
        self.assertEqual(names, ["Personal", "Work", "Errands"])

    def test_project_crud_and_safe_task_fallback_to_inbox(self) -> None:
        proj = self.db.create_list("Study", "#8B5CF6")
        task = self.db.create_task("Read chapter 4", list_id=proj.id)
        self.assertEqual(task.list_id, proj.id)
        self.assertEqual(task.list_name, "Study")

        self.db.delete_list(proj.id)
        updated = self.db.get_task(task.id)
        self.assertIsNotNone(updated)
        assert updated is not None
        self.assertIsNone(updated.list_id)
        self.assertIsNone(updated.list_name)

    def test_smart_views_filtering_sorting_and_counts(self) -> None:
        work = self.db.get_lists()[1]
        self.db.create_task("Overdue bill", priority=Priority.URGENT, due_date="2026-12-18", list_id=work.id)
        self.db.create_task("Today standup", priority=Priority.HIGH, due_date="2026-12-20", list_id=work.id)
        self.db.create_task("Next week demo", priority=Priority.MEDIUM, due_date="2026-12-27")
        done = self.db.create_task("Inbox idea", priority=Priority.LOW)
        self.db.toggle_task(done.id)

        counts = self.db.get_counts(today=self.today)
        self.assertEqual(counts["today"], 2)
        self.assertEqual(counts["overdue"], 1)
        self.assertEqual(counts["upcoming"], 1)
        self.assertEqual(counts["inbox"], 1)
        self.assertEqual(counts["completed"], 1)

        today_tasks = self.db.get_tasks("today", today=self.today)
        self.assertEqual([t.title for t in today_tasks], ["Overdue bill", "Today standup"])

        filtered = self.db.get_tasks("all", search="standup", priority_filter=Priority.HIGH, today=self.today)
        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0].title, "Today standup")


class WebAPIIntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.db = TodoDatabase(":memory:")
        self.server = create_server("127.0.0.1", 0, db=self.db, quiet=True)
        self.port = self.server.server_address[1]
        self.base_url = f"http://127.0.0.1:{self.port}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.db.close()

    def _request_raw(
        self,
        method: str,
        path: str,
        body: Dict[str, Any] | None = None,
    ) -> Tuple[int, str, str]:
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            headers = {"Content-Type": "application/json"} if body is not None else {}
            payload = None if body is None else json.dumps(body).encode("utf-8")
            conn.request(method, path, body=payload, headers=headers)
            resp = conn.getresponse()
            raw = resp.read().decode("utf-8")
            return resp.status, resp.getheader("Content-Type", ""), raw
        finally:
            conn.close()

    def _request(
        self,
        method: str,
        path: str,
        body: Dict[str, Any] | None = None,
    ) -> Tuple[int, Dict[str, Any]]:
        status, _ctype, raw = self._request_raw(method, path, body=body)
        return status, json.loads(raw)

    def test_static_frontend_and_health(self) -> None:
        status, ctype, html = self._request_raw("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", ctype)
        self.assertIn("Focus To-Do", html)
        self.assertIn("/static/app.js", html)

        status, ctype, css = self._request_raw("GET", "/static/styles.css")
        self.assertEqual(status, 200)
        self.assertIn("text/css", ctype)
        self.assertIn("--window-bg", css)

        status, _ctype, js = self._request_raw("GET", "/static/app.js")
        self.assertEqual(status, 200)
        self.assertIn("SMART_VIEWS", js)

        # Path traversal guard
        status, _err = self._request("GET", "/static/../../main.py")
        self.assertIn(status, (403, 404))

        status, health = self._request("GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(health["status"], "ok")

    def test_bootstrap_and_theme_settings(self) -> None:
        status, boot = self._request("GET", "/api/bootstrap")
        self.assertEqual(status, 200)
        self.assertEqual([item["name"] for item in boot["lists"]], ["Personal", "Work", "Errands"])
        self.assertEqual(boot["settings"]["theme"], "light")

        status, updated = self._request("PATCH", "/api/settings", {"theme": "dark"})
        self.assertEqual(status, 200)
        self.assertEqual(updated["theme"], "dark")

        status, current = self._request("GET", "/api/settings")
        self.assertEqual(status, 200)
        self.assertEqual(current["theme"], "dark")

        status, err = self._request("PATCH", "/api/settings", {"theme": "sepia"})
        self.assertEqual(status, 400)
        self.assertIn("error", err)

    def test_full_task_and_project_api_lifecycle(self) -> None:
        # Create project
        status, created_proj = self._request("POST", "/api/lists", {"name": "Launch", "color": "#8B5CF6"})
        self.assertEqual(status, 201)
        proj_id = created_proj["list"]["id"]

        # Duplicate project name rejected
        status, dup_err = self._request("POST", "/api/lists", {"name": "Launch", "color": "#3B82F6"})
        self.assertEqual(status, 400)
        self.assertIn("already exists", dup_err["error"])

        # Create tasks
        status, t1_res = self._request(
            "POST",
            "/api/tasks",
            {
                "title": "Ship web version",
                "notes": "Verify API and UI",
                "priority": 4,
                "due_date": today_iso(),
                "list_id": proj_id,
            },
        )
        self.assertEqual(status, 201)
        t1_id = t1_res["task"]["id"]
        self.assertEqual(t1_res["task"]["priority_label"], "Urgent")
        self.assertEqual(t1_res["task"]["list_name"], "Launch")

        status, t2_res = self._request(
            "POST",
            "/api/tasks",
            {
                "title": "Plan roadmap",
                "priority": "low",
                "due_date": offset_iso(3),
            },
        )
        self.assertEqual(status, 201)
        t2_id = t2_res["task"]["id"]

        # Query Today & Upcoming smart views
        status, today_data = self._request("GET", "/api/tasks?view=today")
        self.assertEqual(status, 200)
        self.assertEqual([t["id"] for t in today_data["tasks"]], [t1_id])

        status, upcoming_data = self._request("GET", "/api/tasks?view=upcoming")
        self.assertEqual(status, 200)
        self.assertEqual([t["id"] for t in upcoming_data["tasks"]], [t2_id])

        # Update task
        status, patched = self._request(
            "PATCH",
            f"/api/tasks/{t1_id}",
            {"title": "Ship Focus To-Do Web", "priority": 3, "notes": "All checks green"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(patched["task"]["title"], "Ship Focus To-Do Web")
        self.assertEqual(patched["task"]["priority"], 3)

        # Toggle completion & clear completed
        status, toggled = self._request("POST", f"/api/tasks/{t1_id}/toggle")
        self.assertEqual(status, 200)
        self.assertTrue(toggled["task"]["completed"])
        self.assertEqual(toggled["counts"]["completed"], 1)

        status, cleared = self._request("DELETE", "/api/tasks/completed")
        self.assertEqual(status, 200)
        self.assertEqual(cleared["cleared"], 1)
        self.assertEqual(cleared["counts"]["completed"], 0)

        # Delete project safely moves its tasks to Inbox
        status, t3_res = self._request("POST", "/api/tasks", {"title": "Post-launch review", "list_id": proj_id})
        self.assertEqual(status, 201)
        t3_id = t3_res["task"]["id"]

        status, del_proj = self._request("DELETE", f"/api/lists/{proj_id}")
        self.assertEqual(status, 200)
        self.assertTrue(del_proj["deleted"])

        status, t3_after = self._request("GET", f"/api/tasks/{t3_id}")
        self.assertEqual(status, 200)
        self.assertIsNone(t3_after["task"]["list_id"])

        # Validation error checks
        status, bad_date = self._request("POST", "/api/tasks", {"title": "Bad date", "due_date": "2026-99-99"})
        self.assertEqual(status, 400)
        self.assertIn("YYYY-MM-DD", bad_date["error"])

        status, not_found = self._request("GET", "/api/tasks/999999")
        self.assertEqual(status, 404)
        self.assertIn("not found", not_found["error"].lower())


class VercelDeploymentTests(unittest.TestCase):
    def test_default_db_path_uses_tempdir_on_vercel(self) -> None:
        with patch.dict(os.environ, {"VERCEL": "1"}, clear=False):
            os.environ.pop("TODO_DB_PATH", None)
            expected = Path(tempfile.gettempdir()) / "todo.db"
            self.assertEqual(default_db_path(), expected)

        with patch.dict(os.environ, {"VERCEL": "1", "TODO_DB_PATH": ":memory:"}, clear=False):
            self.assertEqual(str(default_db_path()), ":memory:")

    def test_vercel_json_config_is_valid(self) -> None:
        config_path = Path(__file__).resolve().parent.parent / "vercel.json"
        config = json.loads(config_path.read_text(encoding="utf-8"))
        self.assertIn({"source": "/(.*)", "destination": "/api/index"}, config["rewrites"])
        fn_cfg = config["functions"]["api/index.py"]
        self.assertEqual(fn_cfg["includeFiles"], "todo_app/web/static/**")

    def test_vercel_handler_serves_ui_and_api_on_plain_http_server(self) -> None:
        self.assertTrue(issubclass(vercel_entry.handler, BaseHTTPRequestHandler))

        test_db = TodoDatabase(":memory:")
        prev_db = vercel_entry._DB_INSTANCE
        vercel_entry._DB_INSTANCE = test_db
        server = HTTPServer(("127.0.0.1", 0), vercel_entry.handler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()

        try:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
            try:
                # Root UI route
                conn.request("GET", "/")
                resp = conn.getresponse()
                body = resp.read().decode("utf-8")
                self.assertEqual(resp.status, 200)
                self.assertIn("text/html", resp.getheader("Content-Type", ""))
                self.assertIn("Focus To-Do", body)

                # Direct function URL also serves UI
                conn.request("GET", "/api/index")
                resp = conn.getresponse()
                body = resp.read().decode("utf-8")
                self.assertEqual(resp.status, 200)
                self.assertIn("Focus To-Do", body)

                # Static JS asset
                conn.request("GET", "/static/app.js")
                resp = conn.getresponse()
                body = resp.read().decode("utf-8")
                self.assertEqual(resp.status, 200)
                self.assertIn("SMART_VIEWS", body)

                # REST API CRUD through Vercel handler
                conn.request(
                    "POST",
                    "/api/tasks",
                    body=json.dumps({"title": "Deploy on Vercel", "priority": 3}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                )
                resp = conn.getresponse()
                created = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(resp.status, 201)
                task_id = created["task"]["id"]

                conn.request("GET", "/api/tasks?view=all")
                resp = conn.getresponse()
                listed = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(resp.status, 200)
                self.assertEqual([t["id"] for t in listed["tasks"]], [task_id])

                conn.request("DELETE", f"/api/tasks/{task_id}")
                resp = conn.getresponse()
                deleted = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(resp.status, 200)
                self.assertTrue(deleted["deleted"])
            finally:
                conn.close()
        finally:
            server.shutdown()
            server.server_close()
            test_db.close()
            vercel_entry._DB_INSTANCE = prev_db


if __name__ == "__main__":
    unittest.main()
