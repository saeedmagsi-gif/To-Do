"""Domain models for the Focus To-Do application."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import IntEnum
from typing import Any, Dict, Optional


class Priority(IntEnum):
    """Task priority levels ordered from lowest to highest urgency."""

    LOW = 1
    MEDIUM = 2
    HIGH = 3
    URGENT = 4

    @property
    def label(self) -> str:
        return {
            Priority.LOW: "Low",
            Priority.MEDIUM: "Medium",
            Priority.HIGH: "High",
            Priority.URGENT: "Urgent",
        }[self]

    @classmethod
    def from_value(cls, value: Any) -> "Priority":
        """Parse a Priority from an int, numeric string, or label."""
        if isinstance(value, cls):
            return value
        if isinstance(value, int):
            try:
                return cls(value)
            except ValueError:
                return cls.MEDIUM
        if isinstance(value, str):
            text = value.strip().lower()
            if text.isdigit():
                try:
                    return cls(int(text))
                except ValueError:
                    return cls.MEDIUM
            return cls.from_label(text)
        return cls.MEDIUM

    @classmethod
    def from_label(cls, label: str) -> "Priority":
        mapping = {
            "low": cls.LOW,
            "medium": cls.MEDIUM,
            "high": cls.HIGH,
            "urgent": cls.URGENT,
        }
        return mapping.get(label.strip().lower(), cls.MEDIUM)


@dataclass
class ProjectList:
    """A custom user-defined project or category list."""

    id: int
    name: str
    color: str
    position: int = 0
    created_at: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "color": self.color,
            "position": self.position,
            "created_at": self.created_at,
        }


@dataclass
class Task:
    """A single to-do task item."""

    id: int
    title: str
    notes: str = ""
    priority: Priority = Priority.MEDIUM
    due_date: Optional[str] = None  # ISO YYYY-MM-DD or None
    list_id: Optional[int] = None  # None means Inbox
    completed: bool = False
    completed_at: Optional[str] = None
    created_at: str = ""
    updated_at: str = ""
    list_name: Optional[str] = None
    list_color: Optional[str] = None

    def to_dict(self, today: Optional[date] = None) -> Dict[str, Any]:
        from .date_utils import format_due_date, is_overdue

        due_label, due_status = format_due_date(self.due_date, today=today)
        return {
            "id": self.id,
            "title": self.title,
            "notes": self.notes,
            "priority": int(self.priority),
            "priority_label": self.priority.label,
            "due_date": self.due_date,
            "due_label": due_label,
            "due_status": due_status,
            "is_overdue": is_overdue(self.due_date, completed=self.completed, today=today),
            "list_id": self.list_id,
            "list_name": self.list_name,
            "list_color": self.list_color,
            "completed": self.completed,
            "completed_at": self.completed_at,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }
