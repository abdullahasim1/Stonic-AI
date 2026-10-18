"""
WhatsApp transport 2 of 3 — ADB PHONE AUTOMATION.

Drives the WhatsApp Android app on a connected phone via ADB
(intent URLs + screen taps). Used by reminder_service for scheduled
reminder delivery where no bridge/API is available.

The other two WhatsApp modules are DIFFERENT transports, not duplicates:
- services/whatsapp_simple_bridge.py ... personal bridge (whatsapp-web.js,
  QR pairing, real-time inbound); the server's always-on WhatsApp link.
- services/whatsapp_integration.py ..... Meta WhatsApp Business Cloud API
  (webhook + signature verification); the Cloud API path.
"""

import subprocess
import time
import re
import json
import hashlib
from typing import Dict, List, Optional
from pathlib import Path
from datetime import datetime, timedelta


class WhatsAppAutomation:
    """
    Advanced WhatsApp automation via ADB.
    Handles messaging, chat opening, reminders, and scheduling.
    """

    def __init__(self):
        self._reminders: List[Dict] = []
        self._contacts_cache: Dict[str, str] = {}
        self._chat_history: List[Dict] = []
        self._config_path = Path(__file__).parent.parent / "data" / "whatsapp_config.json"
        self._reminders_path = Path(__file__).parent.parent / "data" / "whatsapp_reminders.json"
        self._load_config()
        self._load_reminders()

    def _load_config(self):
        """Load WhatsApp config."""
        try:
            if self._config_path.exists():
                with open(self._config_path) as f:
                    config = json.load(f)
                    self._contacts_cache = config.get("contacts", {})
        except Exception:
            pass

    def _save_config(self):
        """Save WhatsApp config."""
        try:
            self._config_path.parent.mkdir(exist_ok=True)
            with open(self._config_path, "w") as f:
                json.dump({
                    "contacts": self._contacts_cache,
                }, f, indent=2)
        except Exception:
            pass

    def _load_reminders(self):
        """Load scheduled reminders."""
        try:
            if self._reminders_path.exists():
                with open(self._reminders_path) as f:
                    self._reminders = json.load(f)
        except Exception:
            self._reminders = []

    def _save_reminders(self):
        """Save scheduled reminders."""
        try:
            self._reminders_path.parent.mkdir(exist_ok=True)
            with open(self._reminders_path, "w") as f:
                json.dump(self._reminders, f, indent=2)
        except Exception:
            pass

    # ==========================================
    # CORE WHATSAPP ACTIONS
    # ==========================================

    def send_message(self, phone: str, message: str) -> Dict:
        """Send a WhatsApp message to a phone number."""
        try:
            import urllib.parse
            clean_phone = re.sub(r"[^\d+]", "", phone)
            encoded_msg = urllib.parse.quote(message)
            intent_url = f"https://api.whatsapp.com/send?phone={clean_phone}&text={encoded_msg}"

            # Launch WhatsApp via intent
            cmd = f"shell am start -a android.intent.action.VIEW -d '{intent_url}'"
            result = self._run_adb(cmd)

            if not result["success"]:
                return {"success": False, "output": f"Failed to open WhatsApp: {result['output']}"}

            # Wait for WhatsApp to load
            time.sleep(2.5)

            # Tap send button
            size = self._get_screen_size()
            if size:
                w, h = size
                send_x = int(w * 0.91)
                send_y = int(h * 0.92)
                self._run_adb(f"shell input tap {send_x} {send_y}")

            self._log_chat(phone, message, "sent")
            return {"success": True, "output": f"Message sent to {clean_phone}"}
        except Exception as e:
            return {"success": False, "output": str(e)}

    def open_chat(self, phone: str = None, name: str = None) -> Dict:
        """Open a specific WhatsApp chat by phone number or contact name."""
        try:
            if phone:
                # Open chat via phone number
                clean_phone = re.sub(r"[^\d+]", "", phone)
                intent_url = f"https://api.whatsapp.com/send?phone={clean_phone}"
                cmd = f"shell am start -a android.intent.action.VIEW -d '{intent_url}'"
                result = self._run_adb(cmd)
                time.sleep(2)
                return {"success": result["success"], "output": f"Opened chat with {clean_phone}"}

            elif name:
                # Open WhatsApp first
                self._run_adb("shell am start -n com.whatsapp/.Main")
                time.sleep(1.5)

                # Use search to find contact
                # Tap search icon (top right)
                size = self._get_screen_size()
                if size:
                    w, h = size
                    search_x = int(w * 0.85)
                    search_y = int(h * 0.07)
                    self._run_adb(f"shell input tap {search_x} {search_y}")
                    time.sleep(0.5)

                    # Type contact name
                    self._run_adb(f"shell input text '{name}'")
                    time.sleep(1)

                    # Tap first result
                    result_x = int(w * 0.5)
                    result_y = int(h * 0.2)
                    self._run_adb(f"shell input tap {result_x} {result_y}")
                    time.sleep(1)

                    return {"success": True, "output": f"Opened chat with {name}"}

            return {"success": False, "output": "Provide phone number or contact name"}
        except Exception as e:
            return {"success": False, "output": str(e)}

    def open_whatsapp(self) -> Dict:
        """Open WhatsApp application."""
        try:
            result = self._run_adb("shell am start -n com.whatsapp/.Main")
            return {"success": result["success"], "output": "WhatsApp opened"}
        except Exception as e:
            return {"success": False, "output": str(e)}

    def read_notifications(self, limit: int = 5) -> Dict:
        """Read recent WhatsApp notifications."""
        try:
            result = self._run_adb("shell dumpsys notification --noredact")
            if not result["success"]:
                return {"success": False, "output": "Failed to read notifications"}

            messages = []
            lines = result["output"].splitlines()
            for line in lines:
                if "com.whatsapp" in line and ("tickerText=" in line or "android.title=" in line):
                    clean = line.strip()
                    if clean not in messages:
                        messages.append(clean)
                    if len(messages) >= limit:
                        break

            return {"success": True, "messages": messages}
        except Exception as e:
            return {"success": False, "output": str(e)}

    def get_last_message(self) -> Dict:
        """Get the last WhatsApp message from notifications."""
        result = self.read_notifications(limit=1)
        if result["success"] and result["messages"]:
            msg = result["messages"][0]
            # Try to parse sender and message
            parts = msg.split("android.text=")
            if len(parts) > 1:
                text = parts[1].strip().rstrip('")')
            else:
                text = msg

            return {"success": True, "message": text}
        return {"success": False, "output": "No messages found"}

    # ==========================================
    # REMINDER SYSTEM
    # ==========================================

    def schedule_reminder(self, phone: str, message: str, remind_at: str, contact_name: str = "") -> Dict:
        """Schedule a WhatsApp reminder.
        
        Args:
            phone: Phone number to message
            message: Reminder message
            remind_at: ISO format datetime or relative like "30m", "2h", "tomorrow 10am"
            contact_name: Optional contact name for reference
        """
        try:
            # Parse remind_at
            if remind_at.startswith("+"):
                # Relative time like "+30m", "+2h", "+1d"
                unit = remind_at[-1]
                value = int(remind_at[1:-1])
                if unit == "m":
                    scheduled_time = datetime.now() + timedelta(minutes=value)
                elif unit == "h":
                    scheduled_time = datetime.now() + timedelta(hours=value)
                elif unit == "d":
                    scheduled_time = datetime.now() + timedelta(days=value)
                else:
                    return {"success": False, "output": f"Unknown time unit: {unit}"}
            elif remind_at.startswith("tomorrow"):
                # Tomorrow at specific time
                time_str = remind_at.replace("tomorrow", "").strip()
                if time_str:
                    hour, minute = map(int, time_str.replace("am", "").replace("pm", "").split(":"))
                    if "pm" in remind_at and hour < 12:
                        hour += 12
                    scheduled_time = datetime.now().replace(hour=hour, minute=minute, second=0) + timedelta(days=1)
                else:
                    scheduled_time = datetime.now().replace(hour=9, minute=0, second=0) + timedelta(days=1)
            else:
                # Try ISO format
                scheduled_time = datetime.fromisoformat(remind_at)

            reminder_id = hashlib.md5(f"{phone}{message}{scheduled_time}".encode()).hexdigest()[:8]

            reminder = {
                "id": reminder_id,
                "phone": phone,
                "contact_name": contact_name,
                "message": message,
                "scheduled_at": scheduled_time.isoformat(),
                "created_at": datetime.now().isoformat(),
                "status": "pending",
            }

            self._reminders.append(reminder)
            self._save_reminders()

            return {
                "success": True,
                "reminder_id": reminder_id,
                "scheduled_at": scheduled_time.strftime("%Y-%m-%d %H:%M"),
                "output": f"Reminder scheduled for {scheduled_time.strftime('%Y-%m-%d %H:%M')}"
            }
        except Exception as e:
            return {"success": False, "output": str(e)}

    def check_reminders(self) -> List[Dict]:
        """Check and execute due reminders."""
        now = datetime.now()
        due_reminders = []
        remaining = []

        for reminder in self._reminders:
            if reminder["status"] != "pending":
                continue

            scheduled_time = datetime.fromisoformat(reminder["scheduled_at"])
            if now >= scheduled_time:
                # Send the reminder
                result = self.send_message(reminder["phone"], reminder["message"])
                reminder["status"] = "sent" if result["success"] else "failed"
                reminder["sent_at"] = now.isoformat()
                due_reminders.append(reminder)
            else:
                remaining.append(reminder)

        self._reminders = remaining + [r for r in self._reminders if r["status"] != "pending"]
        self._save_reminders()

        return due_reminders

    def get_reminders(self, status: str = "pending") -> List[Dict]:
        """Get reminders by status."""
        return [r for r in self._reminders if r["status"] == status]

    def cancel_reminder(self, reminder_id: str) -> Dict:
        """Cancel a scheduled reminder."""
        for i, reminder in enumerate(self._reminders):
            if reminder["id"] == reminder_id:
                self._reminders[i]["status"] = "cancelled"
                self._save_reminders()
                return {"success": True, "output": "Reminder cancelled"}
        return {"success": False, "output": "Reminder not found"}

    # ==========================================
    # CONTACT MANAGEMENT
    # ==========================================

    def save_contact(self, name: str, phone: str) -> Dict:
        """Save a contact for quick access."""
        self._contacts_cache[name.lower()] = phone
        self._save_config()
        return {"success": True, "output": f"Contact '{name}' saved"}

    def get_contact(self, name: str) -> Optional[str]:
        """Get phone number by contact name."""
        return self._contacts_cache.get(name.lower())

    def list_contacts(self) -> Dict:
        """List all saved contacts."""
        return {"success": True, "contacts": self._contacts_cache}

    # ==========================================
    # NATURAL LANGUAGE PARSING
    # ==========================================

    def parse_command(self, text: str) -> Optional[Dict]:
        """Parse natural language WhatsApp command."""
        text_lower = text.lower()

        # Send WhatsApp message pattern
        patterns = [
            r"whatsapp\s+(?:to\s+)?(\+?\d[\d\s\-]+)\s*(?:saying|message|msg|pe|ko)?\s*(.+)",
            r"send\s+(?:whatsapp|message|msg)\s+(?:to\s+)?(\+?\d[\d\s\-]+)\s*(?:saying|message|msg|pe|ko)?\s*(.+)",
            r"(?:message|msg|whatsapp)\s+(.+?)\s+(?:on|pe|ko|saying|ki)\s+(.+)",
        ]

        for pattern in patterns:
            match = re.search(pattern, text_lower)
            if match:
                phone = match.group(1).strip()
                message = match.group(2).strip()
                return {"action": "send", "phone": phone, "message": message}

        # Open chat pattern
        open_patterns = [
            r"open\s+(?:chat|whatsapp)\s+(?:with\s+)?(.+)",
            r"chat\s+(?:with\s+)?(.+)",
        ]

        for pattern in open_patterns:
            match = re.search(pattern, text_lower)
            if match:
                name = match.group(1).strip()
                phone = self.get_contact(name)
                if phone:
                    return {"action": "open", "phone": phone, "name": name}
                return {"action": "open", "name": name}

        # Reminder pattern
        reminder_patterns = [
            r"remind\s+(?:me\s+)?(?:to\s+)?(?:send\s+)?(?:whatsapp|message|msg)\s+(?:to\s+)?(.+?)\s+(?:at|by|before)\s+(.+?)\s+(?:saying|that|ki|ke)\s+(.+)",
            r"(?:schedule|set)\s+(?:reminder|alarm)\s+(?:to\s+)?(?:send\s+)?(?:whatsapp|message)\s+(?:to\s+)?(.+?)\s+(?:at|by|before)\s+(.+?)\s+(?:saying|that|ki|ke)\s+(.+)",
        ]

        for pattern in reminder_patterns:
            match = re.search(pattern, text_lower)
            if match:
                name = match.group(1).strip()
                time_str = match.group(2).strip()
                message = match.group(3).strip()
                phone = self.get_contact(name) or name
                return {"action": "reminder", "phone": phone, "name": name, "time": time_str, "message": message}

        return None

    # ==========================================
    # HELPERS
    # ==========================================

    def _run_adb(self, cmd: str) -> Dict:
        """Run an ADB command."""
        try:
            result = subprocess.run(
                f"adb {cmd}",
                shell=True, capture_output=True, text=True, timeout=15
            )
            if result.returncode == 0:
                return {"success": True, "output": result.stdout.strip()}
            else:
                return {"success": False, "output": result.stderr.strip() or result.stdout.strip()}
        except Exception as e:
            return {"success": False, "output": str(e)}

    def _get_screen_size(self):
        """Get phone screen size."""
        try:
            result = self._run_adb("shell wm size")
            if result["success"]:
                match = re.search(r"(\d+)x(\d+)", result["output"])
                if match:
                    return int(match.group(1)), int(match.group(2))
        except Exception:
            pass
        return None

    def _log_chat(self, phone: str, message: str, direction: str):
        """Log chat message."""
        self._chat_history.append({
            "phone": phone,
            "message": message,
            "direction": direction,
            "timestamp": datetime.now().isoformat(),
        })
        # Keep last 100
        if len(self._chat_history) > 100:
            self._chat_history = self._chat_history[-100:]

    def get_chat_history(self, phone: str = None, limit: int = 20) -> List[Dict]:
        """Get chat history."""
        if phone:
            return [c for c in self._chat_history if c["phone"] == phone][-limit:]
        return self._chat_history[-limit:]

    def get_status(self) -> Dict:
        """Get WhatsApp automation status."""
        return {
            "contacts_count": len(self._contacts_cache),
            "pending_reminders": len([r for r in self._reminders if r["status"] == "pending"]),
            "chat_history_count": len(self._chat_history),
        }


# Singleton instance
whatsapp = WhatsAppAutomation()
