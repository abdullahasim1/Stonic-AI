"""
Notification Relay — Phone to Desktop Push Notifications

Monitors phone notifications and pushes them to desktop via WebSocket.
Supports filtering, snoozing, and action buttons.
"""

import subprocess
import time
import json
import hashlib
from typing import Dict, List, Optional
from pathlib import Path
from datetime import datetime


class NotificationRelay:
    """
    Relays phone notifications to desktop via WebSocket.
    Tracks seen notifications to avoid duplicates.
    """

    def __init__(self):
        self._active = False
        self._seen_hashes: set = set()
        self._history: List[Dict] = []
        self._filters: List[str] = []  # Apps to filter OUT
        self._max_history = 100
        self._config_path = Path(__file__).parent.parent / "data" / "notification_filters.json"
        self._load_filters()

    def _load_filters(self):
        """Load notification filters."""
        try:
            if self._config_path.exists():
                with open(self._config_path) as f:
                    data = json.load(f)
                    self._filters = data.get("ignore_apps", [])
        except Exception:
            pass

    def _save_filters(self):
        """Save notification filters."""
        try:
            self._config_path.parent.mkdir(exist_ok=True)
            with open(self._config_path, "w") as f:
                json.dump({"ignore_apps": self._filters}, f, indent=2)
        except Exception:
            pass

    def poll_notifications(self, adb_func) -> List[Dict]:
        """Poll phone for new notifications. Returns only NEW ones."""
        try:
            result = adb_func("shell dumpsys notification --noredact")
            if not result.get("success"):
                return []

            new_notifs = []
            current_time = datetime.now().isoformat()

            # Parse notification blocks
            lines = result["output"].splitlines()
            notif_block = []
            in_notif = False

            for line in lines:
                if "NotificationRecord(" in line or "pkg=" in line:
                    if notif_block:
                        parsed = self._parse_notif_block(notif_block, current_time)
                        if parsed and parsed["hash"] not in self._seen_hashes:
                            if not self._is_filtered(parsed.get("app", "")):
                                new_notifs.append(parsed)
                                self._seen_hashes.add(parsed["hash"])
                    notif_block = [line]
                    in_notif = True
                elif in_notif:
                    notif_block.append(line)

            # Don't forget last block
            if notif_block:
                parsed = self._parse_notif_block(notif_block, current_time)
                if parsed and parsed["hash"] not in self._seen_hashes:
                    if not self._is_filtered(parsed.get("app", "")):
                        new_notifs.append(parsed)
                        self._seen_hashes.add(parsed["hash"])

            # Track history
            self._history.extend(new_notifs)
            if len(self._history) > self._max_history:
                self._history = self._history[-self._max_history:]

            # Keep seen hashes manageable
            if len(self._seen_hashes) > 500:
                self._seen_hashes = set(list(self._seen_hashes)[-250:])

            return new_notifs
        except Exception:
            return []

    def _parse_notif_block(self, lines: List[str], timestamp: str) -> Optional[Dict]:
        """Parse a single notification block."""
        try:
            app = ""
            title = ""
            text = ""
            priority = "normal"

            for line in lines:
                if "pkg=" in line:
                    pkg_match = line.split("pkg=")[1].split()[0].rstrip(")")
                    app = pkg_match
                if "android.title=" in line:
                    title = line.split("android.title=")[1].strip()
                if "android.text=" in line:
                    text = line.split("android.text=")[1].strip()
                if "priority=" in line:
                    p = line.split("priority=")[1].strip()
                    if p in ("3", "4"):
                        priority = "high"

            if not title and not text:
                return None

            content = f"{app}:{title}:{text}"
            notif_hash = hashlib.md5(content.encode()).hexdigest()[:12]

            return {
                "app": app,
                "title": title,
                "text": text,
                "priority": priority,
                "timestamp": timestamp,
                "hash": notif_hash,
            }
        except Exception:
            return None

    def _is_filtered(self, app: str) -> bool:
        """Check if app is in filter list."""
        return any(f.lower() in app.lower() for f in self._filters)

    def add_filter(self, app_name: str) -> Dict:
        """Add an app to the filter list."""
        if app_name not in self._filters:
            self._filters.append(app_name)
            self._save_filters()
        return {"success": True, "filters": self._filters}

    def remove_filter(self, app_name: str) -> Dict:
        """Remove an app from the filter list."""
        if app_name in self._filters:
            self._filters.remove(app_name)
            self._save_filters()
        return {"success": True, "filters": self._filters}

    def get_history(self, limit: int = 20) -> List[Dict]:
        """Get notification history."""
        return self._history[-limit:]

    def clear_history(self):
        """Clear notification history."""
        self._history.clear()
        self._seen_hashes.clear()

    def get_status(self) -> Dict:
        """Get relay status."""
        return {
            "active": self._active,
            "filters": self._filters,
            "history_count": len(self._history),
            "seen_count": len(self._seen_hashes),
        }


# Singleton instance
notification_relay = NotificationRelay()
