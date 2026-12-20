"""Entry point for the Focus To-Do local web application."""

from __future__ import annotations

import argparse
import os
import sys
import threading
import webbrowser
from typing import Optional

from todo_app.database import TodoDatabase
from todo_app.web.server import TodoHTTPServer, create_server

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8765


def _bind_server(
    host: str,
    port: Optional[int],
    db: TodoDatabase,
    *,
    quiet: bool = False,
) -> TodoHTTPServer:
    """Bind to the requested port, or scan a short range if no explicit port was given."""
    if port is not None:
        return create_server(host, port, db=db, quiet=quiet)

    last_err: Optional[OSError] = None
    for candidate in range(DEFAULT_PORT, DEFAULT_PORT + 20):
        try:
            return create_server(host, candidate, db=db, quiet=quiet)
        except OSError as exc:
            last_err = exc
    raise OSError(f"Could not bind to any port in {DEFAULT_PORT}-{DEFAULT_PORT + 19}: {last_err}")


def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the Focus To-Do local web application.")
    parser.add_argument("--host", default=DEFAULT_HOST, help=f"Host interface to bind (default: {DEFAULT_HOST})")
    parser.add_argument("--port", type=int, default=None, help=f"Port to listen on (default: {DEFAULT_PORT}, auto-increments if busy)")
    parser.add_argument("--db", default=None, help="Path to SQLite database file (default: data/todo.db or TODO_DB_PATH)")
    parser.add_argument("--no-browser", action="store_true", help="Do not automatically open the web browser")
    parser.add_argument("--quiet", action="store_true", help="Suppress per-request HTTP access logs")
    return parser.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> None:
    args = parse_args(argv)
    db = TodoDatabase(args.db) if args.db else TodoDatabase()
    server = _bind_server(args.host, args.port, db, quiet=args.quiet)
    actual_host, actual_port = server.server_address[:2]
    url = f"http://{actual_host}:{actual_port}"

    print(f"Focus To-Do Web is running at {url}")
    print(f"Database: {os.path.abspath(str(db.db_path))}")
    print("Press Ctrl+C to stop the server.")

    if not args.no_browser:
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down Focus To-Do Web...")
    finally:
        server.server_close()
        db.close()


if __name__ == "__main__":
    main(sys.argv[1:])
