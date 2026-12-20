# Focus To-Do (Local Web App)

The local web application version of **Focus To-Do**, converted from the native Python Tkinter desktop app. It runs 100% offline on `localhost` using Python's standard library (`http.server` + `sqlite3`) with zero external dependencies and uses the exact same SQLite schema (`data/todo.db`).

## Features

- **Smart Views**: `Inbox`, `Today` (includes overdue tasks with overdue alert badges), `Upcoming`, `All Tasks`, and `Completed` with live badge counts.
- **Custom Projects / Lists**: Create, color-code, edit, and delete project lists (via hover buttons or right-click context menu). Deleting a project safely moves its tasks to `Inbox`. Starter lists (`Personal`, `Work`, `Errands`) are created on first launch.
- **Priorities**: Four priority levels (`Low`, `Medium`, `High`, `Urgent`) with color-coded checkbox rings and badges.
- **Due Dates & Calendar Picker**: Quick date presets (`Today`, `Tomorrow`, `+7 Days`, `Clear`), an interactive month calendar picker, and overdue highlighting.
- **Task Detail Inspector**: Click any task to edit its title, notes, priority, due date, project assignment, or completion state.
- **Search, Filter & Sort**: Live search across titles/notes/projects, filter by priority, toggle completed tasks (`Show Done`), and sort by `Smart`, `Due Date`, `Priority`, `Title (A-Z)`, or `Newest`.
- **Light & Dark Themes**: Persisted locally in SQLite across browser reloads and restarts.
- **Responsive Layout**: Adapts cleanly from desktop 3-pane layout to narrow/mobile viewports.

## How to Run

- **Double-click** `run.bat`, or
- **Run from terminal**:
  ```powershell
  python main.py
  ```
  This starts the local server (default `http://127.0.0.1:8765`, automatically picking the next free port if busy) and opens Focus To-Do in your default web browser.

### Optional CLI Flags

```powershell
# Use a custom port without auto-opening a browser tab
python main.py --port 8080 --no-browser

# Reuse an existing SQLite database (e.g., from the desktop Focus To-Do app)
python main.py --db "F:\To-Do-App\data\todo.db"
```

You can also set the `TODO_DB_PATH` environment variable to point to an existing `todo.db`.

## Keyboard Shortcuts

| Shortcut | Action |
| --- | --- |
| `N` | Focus quick-add task input |
| `/` or `Ctrl + K` | Focus search box |
| `Alt + D` | Toggle Light / Dark theme |
| `Alt + 1` – `Alt + 5` | Switch Smart Views (Inbox, Today, Upcoming, All, Completed) |
| `Ctrl + S` | Save edits in Task Detail Inspector |
| `Esc` | Close modal or Task Detail Inspector |
| `?` | Open keyboard shortcuts guide |

## Running Tests

```powershell
python -m unittest discover -s tests -v
```
