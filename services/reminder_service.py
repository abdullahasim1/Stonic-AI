"""
Reminder Service — Smart Scheduling with WhatsApp Delivery

Features:
1. Schedule reminders with natural language
2. Recurring reminders (daily, weekly, monthly)
3. Smart reminders based on context
4. WhatsApp delivery for all reminders
"""

import json
import time
from typing import Dict, List, Optional
from pathlib import Path
from datetime import datetime, timedelta
import hashlib


class ReminderService:
    """
    Smart reminder system with WhatsApp delivery.
    """

    def __init__(self):
        self._reminders: List[Dict] = []
        self._recurring_rules: List[Dict] = []
        self._config_path = Path(__file__).parent.parent / "data" / "reminders.json"
        self._load()

    def _load(self):
        """Load reminders."""
        try:
            if self._config_path.exists():
                with open(self._config_path) as f:
                    data = json.load(f)
                    self._reminders = data.get("reminders", [])
                    self._recurring_rules = data.get("recurring", [])
        except Exception:
            pass

    def _save(self):
        """Save reminders."""
        try:
            self._config_path.parent.mkdir(exist_ok=True)
            with open(self._config_path, "w") as f:
                json.dump({
                    "reminders": self._reminders,
                    "recurring": self._recurring_rules,
                }, f, indent=2)
        except Exception:
            pass

    # ==========================================
    # REMINDER CREATION
    # ==========================================

    def create_reminder(self, phone: str, message: str, remind_at: str, 
                       contact_name: str = "", recurring: str = None) -> Dict:
        """Create a reminder with natural language time parsing.
        
        Args:
            phone: Phone number to message
            message: Reminder message
            remind_at: Natural time like "30 minutes", "2 hours", "tomorrow 10am", "every day 9am"
            contact_name: Optional contact name
            recurring: Optional recurring pattern (daily, weekly, monthly)
        """
        # Parse time
        scheduled_time = self._parse_time(remind_at)
        if not scheduled_time:
            return {"success": False, "output": f"Could not parse time: {remind_at}"}

        reminder_id = hashlib.md5(f"{phone}{message}{time.time()}".encode()).hexdigest()[:8]

        reminder = {
            "id": reminder_id,
            "phone": phone,
            "contact_name": contact_name,
            "message": message,
            "scheduled_at": scheduled_time.isoformat(),
            "created_at": datetime.now().isoformat(),
            "status": "pending",
            "recurring": recurring,
        }

        self._reminders.append(reminder)

        if recurring:
            self._recurring_rules.append({
                "reminder_id": reminder_id,
                "pattern": recurring,
                "last_fired": None,
            })

        self._save()

        return {
            "success": True,
            "reminder_id": reminder_id,
            "scheduled_at": scheduled_time.strftime("%Y-%m-%d %H:%M"),
            "recurring": recurring,
        }

    def _parse_time(self, time_str: str) -> Optional[datetime]:
        """Parse natural language time string."""
        now = datetime.now()
        time_str = time_str.lower().strip()

        # Relative times: "+30m", "+2h", "+1d"
        if time_str.startswith("+"):
            unit = time_str[-1]
            try:
                value = int(time_str[1:-1])
                if unit == "m":
                    return now + timedelta(minutes=value)
                elif unit == "h":
                    return now + timedelta(hours=value)
                elif unit == "d":
                    return now + timedelta(days=value)
            except ValueError:
                pass

        # "in X minutes/hours"
        in_match = time_str.replace("in ", "").replace("minutes", "m").replace("hours", "h").replace("mins", "m").replace("hrs", "h")
        if in_match != time_str:
            return self._parse_time("+" + in_match)

        # "tomorrow at 10am"
        if "tomorrow" in time_str:
            time_part = time_str.replace("tomorrow", "").replace("at", "").strip()
            if time_part:
                try:
                    if "am" in time_part:
                        hour = int(time_part.replace("am", "").strip())
                        return now.replace(hour=hour, minute=0, second=0) + timedelta(days=1)
                    elif "pm" in time_part:
                        hour = int(time_str.replace("pm", "").strip())
                        if hour < 12:
                            hour += 12
                        return now.replace(hour=hour, minute=0, second=0) + timedelta(days=1)
                except ValueError:
                    pass
            return now.replace(hour=9, minute=0, second=0) + timedelta(days=1)

        # "today at 5pm"
        if "today" in time_str:
            time_part = time_str.replace("today", "").replace("at", "").strip()
            if time_part:
                try:
                    if "am" in time_part:
                        hour = int(time_part.replace("am", "").strip())
                        return now.replace(hour=hour, minute=0, second=0)
                    elif "pm" in time_part:
                        hour = int(time_part.replace("pm", "").strip())
                        if hour < 12:
                            hour += 12
                        return now.replace(hour=hour, minute=0, second=0)
                except ValueError:
                    pass

        # "every day at 9am"
        if "every" in time_str:
            time_part = time_str.split("at")[-1].strip() if "at" in time_str else "9am"
            return self._parse_time(f"tomorrow at {time_part}")

        # Plain time like "10am", "5pm", "14:30"
        try:
            if "am" in time_str:
                hour = int(time_str.replace("am", "").strip())
                scheduled = now.replace(hour=hour, minute=0, second=0)
                if scheduled <= now:
                    scheduled += timedelta(days=1)
                return scheduled
            elif "pm" in time_str:
                hour = int(time_str.replace("pm", "").strip())
                if hour < 12:
                    hour += 12
                scheduled = now.replace(hour=hour, minute=0, second=0)
                if scheduled <= now:
                    scheduled += timedelta(days=1)
                return scheduled
            elif ":" in time_str:
                parts = time_str.split(":")
                hour, minute = int(parts[0]), int(parts[1])
                scheduled = now.replace(hour=hour, minute=minute, second=0)
                if scheduled <= now:
                    scheduled += timedelta(days=1)
                return scheduled
        except ValueError:
            pass

        return None

    # ==========================================
    # REMINDER MANAGEMENT
    # ==========================================

    def check_and_fire(self, whatsapp_service) -> List[Dict]:
        """Check for due reminders and fire them."""
        now = datetime.now()
        fired = []
        remaining = []

        for reminder in self._reminders:
            if reminder["status"] != "pending":
                continue

            scheduled_time = datetime.fromisoformat(reminder["scheduled_at"])
            if now >= scheduled_time:
                # Fire the reminder
                result = whatsapp_service.send_message(reminder["phone"], reminder["message"])
                reminder["status"] = "sent" if result["success"] else "failed"
                reminder["sent_at"] = now.isoformat()
                fired.append(reminder)

                # Handle recurring
                if reminder.get("recurring"):
                    self._create_next_recurring(reminder)
            else:
                remaining.append(reminder)

        self._reminders = remaining + [r for r in self._reminders if r["status"] not in ("sent", "failed")]
        self._save()

        return fired

    def _create_next_recurring(self, reminder: Dict):
        """Create next occurrence of recurring reminder."""
        pattern = reminder.get("recurring")
        if not pattern:
            return

        last_time = datetime.fromisoformat(reminder["scheduled_at"])
        message = reminder["message"]
        phone = reminder["phone"]
        contact_name = reminder.get("contact_name", "")

        # Calculate next time based on pattern
        if pattern == "daily":
            next_time = last_time + timedelta(days=1)
        elif pattern == "weekly":
            next_time = last_time + timedelta(weeks=1)
        elif pattern == "monthly":
            next_time = last_time + timedelta(days=30)
        else:
            return

        new_id = hashlib.md5(f"{phone}{message}{time.time()}".encode()).hexdigest()[:8]

        new_reminder = {
            "id": new_id,
            "phone": phone,
            "contact_name": contact_name,
            "message": message,
            "scheduled_at": next_time.isoformat(),
            "created_at": datetime.now().isoformat(),
            "status": "pending",
            "recurring": pattern,
        }

        self._reminders.append(new_reminder)
        self._save()

    def get_pending(self) -> List[Dict]:
        """Get all pending reminders."""
        return [r for r in self._reminders if r["status"] == "pending"]

    def get_all(self, status: str = None) -> List[Dict]:
        """Get all reminders optionally filtered by status."""
        if status:
            return [r for r in self._reminders if r["status"] == status]
        return self._reminders

    def cancel(self, reminder_id: str) -> Dict:
        """Cancel a reminder."""
        for reminder in self._reminders:
            if reminder["id"] == reminder_id:
                reminder["status"] = "cancelled"
                self._save()
                return {"success": True, "output": "Reminder cancelled"}
        return {"success": False, "output": "Reminder not found"}

    def cancel_all(self) -> Dict:
        """Cancel all pending reminders."""
        count = 0
        for reminder in self._reminders:
            if reminder["status"] == "pending":
                reminder["status"] = "cancelled"
                count += 1
        self._save()
        return {"success": True, "output": f"Cancelled {count} reminders"}

    def get_upcoming(self, hours: int = 24) -> List[Dict]:
        """Get reminders due in the next N hours."""
        now = datetime.now()
        cutoff = now + timedelta(hours=hours)
        return [
            r for r in self._reminders
            if r["status"] == "pending"
            and datetime.fromisoformat(r["scheduled_at"]) <= cutoff
        ]

    # ==========================================
    # NATURAL LANGUAGE CREATION
    # ==========================================

    def parse_and_create(self, text: str, whatsapp_service) -> Dict:
        """Parse natural language reminder request and create reminder."""
        import re
        text_lower = text.lower()

        # Pattern: "remind me to message X at Y saying Z"
        patterns = [
            r"remind\s+(?:me\s+)?(?:to\s+)?(?:send\s+)?(?:message|msg|whatsapp)\s+(.+?)\s+(?:at|by|before|in)\s+(.+?)\s+(?:saying|that|message|msg|ki|ke|body)\s+(.+)",
            r"(?:schedule|set)\s+reminder\s+(?:to\s+)?(?:send\s+)?(?:message|msg|whatsapp)\s+(.+?)\s+(?:at|by|before|in)\s+(.+?)\s+(?:saying|that|message|msg|ki|ke|body)\s+(.+)",
        ]

        for pattern in patterns:
            match = re.search(pattern, text_lower)
            if match:
                name = match.group(1).strip()
                time_str = match.group(2).strip()
                message = match.group(3).strip()

                # Get phone from contacts
                phone = whatsapp_service.get_contact(name)
                if not phone:
                    phone = name  # Use name as phone if not in contacts

                return self.create_reminder(phone, message, time_str, contact_name=name)

        return {"success": False, "output": "Could not parse reminder. Try: 'Remind me to message [name] at [time] saying [message]'"}

    def get_status(self) -> Dict:
        """Get reminder service status."""
        return {
            "total_reminders": len(self._reminders),
            "pending": len([r for r in self._reminders if r["status"] == "pending"]),
            "sent": len([r for r in self._reminders if r["status"] == "sent"]),
            "cancelled": len([r for r in self._reminders if r["status"] == "cancelled"]),
        }


# Singleton instance
reminder_service = ReminderService()
