"""
Notification Filter — Smart Categorization, Prioritization, and Digest
"""

import json
import uuid
from pathlib import Path
from datetime import datetime, timedelta
from typing import Any, Optional
from collections import Counter


class NotificationFilter:
    """Categorizes, prioritizes, and manages notifications intelligently."""

    def __init__(self) -> None:
        self._data_path: Path = Path(__file__).parent.parent / "data" / "notifications.json"
        self._notifications: list[dict[str, Any]] = []
        self._load()

    def _load(self) -> None:
        try:
            if self._data_path.exists():
                with open(self._data_path) as f:
                    self._notifications = json.load(f).get("notifications", [])
        except Exception:
            pass

    def _save(self) -> None:
        try:
            self._data_path.parent.mkdir(exist_ok=True)
            with open(self._data_path, "w") as f:
                json.dump({"notifications": self._notifications}, f, indent=2)
        except Exception:
            pass

    async def _categorize(self, source: str, title: str, body: str) -> dict[str, str]:
        source_lower = source.lower()
        text = f"{title} {body}".lower()
        category = "general"
        if any(w in source_lower for w in ["slack", "teams", "jira", "github", "gitlab", "linear"]):
            category = "work"
        elif any(w in source_lower for w in ["whatsapp", "telegram", "signal", "instagram", "twitter"]):
            category = "social"
        elif any(w in source_lower for w in ["system", "update", "security", "backup", "server"]):
            category = "system"
        elif any(w in source_lower for w in ["personal", "family", "health"]):
            category = "personal"

        priority = "normal"
        urgent_words = ["urgent", "asap", "critical", "emergency", "deadline", "breaking", "immediately"]
        spam_words = ["unsubscribe", "promo", "offer", "sale", "newsletter", "marketing", "deal"]
        low_words = ["digest", "summary", "weekly", "monthly", "newsletter", "update"]
        if any(w in text for w in urgent_words):
            priority = "urgent"
        elif any(w in text for w in spam_words):
            priority = "spam"
        elif any(w in text for w in low_words):
            priority = "low"
        return {"category": category, "priority": priority}

    async def add_notification(self, source: str, title: str, body: str) -> dict[str, Any]:
        labels = await self._categorize(source, title, body)
        notif: dict[str, Any] = {
            "id": uuid.uuid4().hex[:8],
            "source": source,
            "title": title,
            "body": body,
            "priority": labels["priority"],
            "category": labels["category"],
            "timestamp": datetime.now().isoformat(),
            "read": False,
            "action_taken": None,
        }
        self._notifications.append(notif)
        self._save()
        return notif

    async def get_notifications(
        self,
        priority: Optional[str] = None,
        category: Optional[str] = None,
        unread_only: bool = False,
    ) -> list[dict[str, Any]]:
        results = self._notifications
        if priority:
            results = [n for n in results if n["priority"] == priority]
        if category:
            results = [n for n in results if n["category"] == category]
        if unread_only:
            results = [n for n in results if not n["read"]]
        return results

    async def mark_read(self, notification_id: str) -> bool:
        for n in self._notifications:
            if n["id"] == notification_id:
                n["read"] = True
                self._save()
                return True
        return False

    async def get_summary(self) -> dict[str, Any]:
        priority_counts = Counter(n["priority"] for n in self._notifications)
        category_counts = Counter(n["category"] for n in self._notifications)
        unread = sum(1 for n in self._notifications if not n["read"])
        return {
            "total": len(self._notifications),
            "unread": unread,
            "by_priority": dict(priority_counts),
            "by_category": dict(category_counts),
        }

    async def auto_action(self, notification_id: str) -> dict[str, Any]:
        for n in self._notifications:
            if n["id"] == notification_id:
                action = "none"
                if n["priority"] == "spam":
                    action = "archived"
                    n["read"] = True
                elif n["priority"] == "urgent":
                    action = "flagged_for_review"
                elif n["category"] == "work" and n["priority"] == "normal":
                    action = "queued_for_focus_time"
                else:
                    action = "acknowledged"
                    n["read"] = True
                n["action_taken"] = action
                self._save()
                return {"notification_id": notification_id, "action": action}
        return {"error": "Notification not found"}

    async def get_digest(self, hours: int = 24) -> dict[str, Any]:
        cutoff = (datetime.now() - timedelta(hours=hours)).isoformat()
        recent = [n for n in self._notifications if n["timestamp"] >= cutoff]
        if not recent:
            return {"period_hours": hours, "count": 0, "notifications": [], "summary": "No notifications in this period."}
        priority_counts = Counter(n["priority"] for n in recent)
        category_counts = Counter(n["category"] for n in recent)
        summary_lines = []
        urgent = [n for n in recent if n["priority"] == "urgent"]
        if urgent:
            summary_lines.append(f"{len(urgent)} URGENT need attention")
        normal = [n for n in recent if n["priority"] == "normal"]
        if normal:
            summary_lines.append(f"{len(normal)} normal priority")
        return {
            "period_hours": hours,
            "count": len(recent),
            "by_priority": dict(priority_counts),
            "by_category": dict(category_counts),
            "notifications": [{"title": n["title"], "source": n["source"], "priority": n["priority"]} for n in recent[:15]],
            "summary": "; ".join(summary_lines) if summary_lines else "All quiet.",
        }

    async def clear_old(self, older_than_days: int = 7) -> dict[str, Any]:
        cutoff = (datetime.now() - timedelta(days=older_than_days)).isoformat()
        before = len(self._notifications)
        self._notifications = [n for n in self._notifications if n["timestamp"] >= cutoff]
        removed = before - len(self._notifications)
        self._save()
        return {"removed": removed, "remaining": len(self._notifications)}


notification_filter = NotificationFilter()
