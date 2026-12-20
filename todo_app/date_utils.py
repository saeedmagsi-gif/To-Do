"""Date parsing, classification, and human-friendly formatting utilities."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Optional, Tuple


def today_iso(today: Optional[date] = None) -> str:
    """Return today's date as YYYY-MM-DD."""
    return (today or date.today()).isoformat()


def offset_iso(days: int, today: Optional[date] = None) -> str:
    """Return a date offset from today as YYYY-MM-DD."""
    return ((today or date.today()) + timedelta(days=days)).isoformat()


def parse_iso_date(value: Optional[str]) -> Optional[date]:
    """Parse an ISO YYYY-MM-DD string into a date, returning None if invalid or empty."""
    if not value:
        return None
    text = value.strip()
    if not text:
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def validate_due_date(value: Optional[str]) -> Tuple[bool, Optional[str], str]:
    """Validate user-entered due date text.

    Returns (is_valid, normalized_iso_or_none, error_message).
    """
    if value is None or not value.strip():
        return True, None, ""

    cleaned = value.strip().lower()
    if cleaned in ("none", "no date", "-"):
        return True, None, ""
    if cleaned == "today":
        return True, today_iso(), ""
    if cleaned == "tomorrow":
        return True, offset_iso(1), ""
    if cleaned in ("next week", "+7d"):
        return True, offset_iso(7), ""

    parsed = parse_iso_date(value.strip())
    if parsed is None:
        return False, None, "Use YYYY-MM-DD format (e.g., 2026-12-25) or leave empty."
    return True, parsed.isoformat(), ""


def is_overdue(due_date_str: Optional[str], completed: bool = False, today: Optional[date] = None) -> bool:
    """Return True if an incomplete task has a due date strictly before today."""
    if completed:
        return False
    parsed = parse_iso_date(due_date_str)
    if parsed is None:
        return False
    return parsed < (today or date.today())


def is_due_today(due_date_str: Optional[str], today: Optional[date] = None) -> bool:
    """Return True if due_date_str matches today."""
    parsed = parse_iso_date(due_date_str)
    if parsed is None:
        return False
    return parsed == (today or date.today())


def is_upcoming(due_date_str: Optional[str], today: Optional[date] = None) -> bool:
    """Return True if due_date_str is strictly after today."""
    parsed = parse_iso_date(due_date_str)
    if parsed is None:
        return False
    return parsed > (today or date.today())


def format_due_date(due_date_str: Optional[str], today: Optional[date] = None) -> Tuple[str, str]:
    """Return a human-friendly label and semantic status tag ('overdue', 'today', 'soon', 'normal', 'none')."""
    parsed = parse_iso_date(due_date_str)
    if parsed is None:
        return "", "none"

    ref = today or date.today()
    delta = (parsed - ref).days

    if delta < -1:
        return f"Overdue ({parsed.strftime('%b %d')})", "overdue"
    if delta == -1:
        return "Yesterday", "overdue"
    if delta == 0:
        return "Today", "today"
    if delta == 1:
        return "Tomorrow", "soon"
    if 2 <= delta <= 6:
        return parsed.strftime("%a, %b %d"), "soon"
    if parsed.year == ref.year:
        return parsed.strftime("%b %d"), "normal"
    return parsed.strftime("%b %d, %Y"), "normal"
