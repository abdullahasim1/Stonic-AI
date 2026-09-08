"""
services/auto_agent.py
======================
Fully Autonomous Agent — Auto-detect, Auto-reply, Auto-send
Monitors email, WhatsApp, notifications and takes action automatically.
"""

import subprocess
import os
import json
import time
import re
import threading
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import psutil

class AutoAgent:
    """Fully autonomous agent that monitors and acts automatically."""

    def __init__(self):
        self.running = False
        self.config = self._load_config()
        self.pending_emails = []
        self.pending_whatsapp = []
        self.unread_notifications = []
        self.auto_reply_enabled = False  # DISABLED by default - only notify
        self.auto_send_enabled = False   # NEVER auto-send without user permission
        self.monitor_thread = None

    def _load_config(self) -> Dict:
        """Load auto agent configuration."""
        config_path = Path("/home/abdullahasim/Jarvis AI/data/auto_agent_config.json")
        if config_path.exists():
            with open(config_path, "r") as f:
                return json.load(f)
        return {
            "auto_reply_email": False,  # NEVER auto-send without permission
            "auto_reply_whatsapp": False,  # NEVER auto-send without permission
            "check_interval": 30,
            "email_signature": "Best regards",
            "whatsapp_greeting": "Hello! I'm currently unavailable. I'll get back to you soon.",
            "notify_desktop": True,
            "auto_send_approved": False  # NEVER auto-send
        }

    def _save_config(self):
        """Save auto agent configuration."""
        config_path = Path("/home/abdullahasim/Jarvis AI/data/auto_agent_config.json")
        config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(config_path, "w") as f:
            json.dump(self.config, f, indent=2)

    # ==========================================
    # EMAIL MONITORING
    # ==========================================

    def check_new_emails(self) -> Dict:
        """Check for new unread emails via Gmail."""
        try:
            # Use xdotool + Chrome to check Gmail
            # This is a simplified version - real implementation would use Gmail API
            result = subprocess.run(
                ["curl", "-s", "https://mail.google.com/mail/u/0/feed/atom"],
                capture_output=True, text=True, timeout=10
            )
            if result.returncode == 0:
                # Parse atom feed for new emails
                emails = self._parse_gmail_feed(result.stdout)
                self.pending_emails = emails
                return {"success": True, "new_emails": len(emails), "emails": emails}
            return {"success": False, "error": "Could not fetch emails"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _parse_gmail_feed(self, feed: str) -> List[Dict]:
        """Parse Gmail atom feed for new emails."""
        emails = []
        entries = re.findall(r'<entry>(.*?)</entry>', feed, re.DOTALL)
        for entry in entries:
            title = re.search(r'<title>(.*?)</title>', entry)
            summary = re.search(r'<summary>(.*?)</summary>', entry)
            link = re.search(r'<link.*?href="(.*?)"', entry)
            emails.append({
                "subject": title.group(1) if title else "No Subject",
                "preview": summary.group(1)[:100] if summary else "",
                "url": link.group(1) if link else ""
            })
        return emails

    def auto_reply_email(self, to: str, subject: str, body: str, reply_text: str, user_approved: bool = False) -> Dict:
        """Reply to an email - ONLY when user explicitly approves."""
        # SAFETY: Never auto-send without user permission
        if not user_approved:
            return {
                "success": False,
                "error": "SAFETY: User approval required to send email",
                "pending": True,
                "to": to,
                "subject": subject,
                "draft_reply": reply_text,
                "message": "Draft ready. Say 'send email to {to}' to confirm."
            }
        try:
            # Open Gmail compose with reply
            reply_subject = f"Re: {subject}" if not subject.startswith("Re:") else subject
            reply_body = f"{reply_text}\n\n{self.config.get('email_signature', 'Best regards')}"

            url = f"https://mail.google.com/mail/?view=cm&fs=1&to={to}&su={reply_subject}&body={reply_body}"
            subprocess.Popen(["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            # Log the action
            self._log_action("email_sent", {
                "to": to,
                "subject": reply_subject,
                "body": reply_body,
                "time": datetime.now().isoformat()
            })

            return {"success": True, "to": to, "subject": reply_subject, "message": "Email compose window opened. Click Send to send."}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_pending_emails(self) -> List[Dict]:
        """Get list of pending emails that need attention."""
        return self.pending_emails

    # ==========================================
    # WHATSAPP MONITORING
    # ==========================================

    def check_whatsapp_messages(self) -> Dict:
        """Check for new WhatsApp messages via ADB."""
        try:
            # Check WhatsApp notifications
            result = subprocess.run(
                ["adb", "shell", "dumpsys", "notification", "--noredact"],
                capture_output=True, text=True, timeout=10
            )
            if result.returncode == 0:
                messages = self._parse_whatsapp_notifications(result.stdout)
                self.pending_whatsapp = messages
                return {"success": True, "new_messages": len(messages), "messages": messages}
            return {"success": False, "error": "Could not check notifications"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _parse_whatsapp_notifications(self, output: str) -> List[Dict]:
        """Parse WhatsApp notifications from ADB output."""
        messages = []
        # Find WhatsApp notification blocks
        blocks = re.findall(r'pkg=com\.whatsapp(.*?)(?=pkg=|$)', output, re.DOTALL)
        for block in blocks:
            # Extract sender and message
            sender = re.search(r'text=(.*?)$', block, re.MULTILINE)
            if sender:
                messages.append({
                    "sender": "Unknown",
                    "message": sender.group(1).strip()[:100],
                    "time": datetime.now().isoformat()
                })
        return messages

    def auto_reply_whatsapp(self, phone: str, message: str, reply_text: str, user_approved: bool = False) -> Dict:
        """Reply to a WhatsApp message - ONLY when user explicitly approves."""
        # SAFETY: Never auto-send without user permission
        if not user_approved:
            return {
                "success": False,
                "error": "SAFETY: User approval required to send WhatsApp",
                "pending": True,
                "phone": phone,
                "draft_reply": reply_text,
                "message": "Draft ready. Say 'send WhatsApp to {phone}' to confirm."
            }
        try:
            # Use ADB to send WhatsApp message
            # Open WhatsApp chat
            subprocess.run([
                "adb", "shell", "am", "start", "-a", "android.intent.action.VIEW",
                "-d", f"whatsapp://send?phone={phone}"
            ], capture_output=True, timeout=10)
            time.sleep(2)

            # Type and send message
            subprocess.run([
                "adb", "shell", "input", "text", reply_text.replace(" ", "%s")
            ], capture_output=True, timeout=10)
            time.sleep(1)

            # Press Enter to send
            subprocess.run(["adb", "shell", "input", "keyevent", "66"], capture_output=True)

            # Log the action
            self._log_action("whatsapp_sent", {
                "phone": phone,
                "message": reply_text,
                "time": datetime.now().isoformat()
            })

            return {"success": True, "phone": phone, "sent": reply_text}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_pending_whatsapp(self) -> List[Dict]:
        """Get list of pending WhatsApp messages."""
        return self.pending_whatsapp

    # ==========================================
    # DESKTOP NOTIFICATIONS
    # ==========================================

    def send_desktop_notification(self, title: str, message: str, urgency: str = "normal") -> Dict:
        """Send desktop notification."""
        try:
            subprocess.run([
                "notify-send", "-u", urgency, title, message
            ], capture_output=True)
            return {"success": True, "title": title, "message": message}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def check_desktop_notifications(self) -> Dict:
        """Check for pending desktop notifications."""
        try:
            # Check notification area
            result = subprocess.run(
                ["gdbus", "call", "--session",
                 "--dest", "org.freedesktop.Notifications",
                 "--object-path", "/org/freedesktop/Notifications",
                 "--method", "org.freedesktop.Notifications.GetNotifications"],
                capture_output=True, text=True, timeout=5
            )
            return {"success": True, "output": result.stdout}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ==========================================
    # SYSTEM MONITORING
    # ==========================================

    def check_system_alerts(self) -> List[Dict]:
        """Check for system alerts (high CPU, low disk, etc.)."""
        alerts = []

        # Check CPU
        cpu = psutil.cpu_percent(interval=0.1)
        if cpu > 90:
            alerts.append({
                "type": "high_cpu",
                "severity": "warning",
                "message": f"CPU usage is high: {cpu}%"
            })

        # Check Memory
        ram = psutil.virtual_memory().percent
        if ram > 90:
            alerts.append({
                "type": "high_memory",
                "severity": "warning",
                "message": f"Memory usage is high: {ram}%"
            })

        # Check Disk
        disk = psutil.disk_usage("/").percent
        if disk > 90:
            alerts.append({
                "type": "low_disk",
                "severity": "critical",
                "message": f"Disk space is low: {disk}% used"
            })

        return alerts

    def check_battery(self) -> Dict:
        """Check battery status."""
        try:
            battery = psutil.sensors_battery()
            if battery:
                return {
                    "success": True,
                    "percent": battery.percent,
                    "plugged": battery.power_plugged,
                    "remaining": battery.secsleft
                }
            return {"success": False, "error": "No battery found"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ==========================================
    # AUTO-RESPONSE ENGINE
    # ==========================================

    def generate_auto_reply(self, context: str, message: str) -> str:
        """Generate intelligent auto-reply based on context."""
        # Simple rule-based auto-reply (can be enhanced with AI)
        message_lower = message.lower()

        if any(w in message_lower for w in ["hello", "hi", "salam", "hey"]):
            return "Hello! I'm currently away. I'll get back to you soon. 😊"
        elif any(w in message_lower for w in ["urgent", "jaldi", "abhi"]):
            return "I see this is urgent. I'll try to respond as soon as possible."
        elif any(w in message_lower for w in ["meeting", "call", "mulaqat"]):
            return "Thanks for the message. I'll check my schedule and get back to you."
        elif any(w in message_lower for w in ["thanks", "shukriya", "thank you"]):
            return "You're welcome! Happy to help. 😊"
        else:
            return self.config.get("whatsapp_greeting", "I'm currently unavailable. I'll respond soon.")

    def should_auto_reply(self, sender: str, message: str) -> bool:
        """Determine if we should auto-reply to this message."""
        # NEVER auto-reply - only notify user
        # User must explicitly command to send
        return False

    # ==========================================
    # MONITORING LOOP
    # ==========================================

    def start_monitoring(self) -> Dict:
        """Start background monitoring."""
        if self.running:
            return {"success": False, "error": "Already running"}

        self.running = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
        return {"success": True, "output": "Monitoring started"}

    def stop_monitoring(self) -> Dict:
        """Stop background monitoring."""
        self.running = False
        return {"success": True, "output": "Monitoring stopped"}

    def _monitor_loop(self):
        """Main monitoring loop."""
        while self.running:
            try:
                # Check for new emails
                email_result = self.check_new_emails()
                if email_result.get("success") and email_result.get("new_emails", 0) > 0:
                    self.send_desktop_notification(
                        "New Emails",
                        f"You have {email_result['new_emails']} new email(s)",
                        "normal"
                    )

                # Check for WhatsApp messages
                wa_result = self.check_whatsapp_messages()
                if wa_result.get("success") and wa_result.get("new_messages", 0) > 0:
                    self.send_desktop_notification(
                        "New WhatsApp Messages",
                        f"You have {wa_result['new_messages']} new message(s)",
                        "normal"
                    )

                # Check system alerts
                alerts = self.check_system_alerts()
                for alert in alerts:
                    self.send_desktop_notification(
                        "System Alert",
                        alert["message"],
                        "critical" if alert["severity"] == "critical" else "normal"
                    )

                # Check battery
                battery = self.check_battery()
                if battery.get("success") and battery.get("percent", 100) < 20:
                    self.send_desktop_notification(
                        "Low Battery",
                        f"Battery is at {battery['percent']}%. Please charge!",
                        "critical"
                    )

                # Sleep for interval
                time.sleep(self.config.get("check_interval", 30))

            except Exception as e:
                print(f"Monitor error: {e}")
                time.sleep(60)

    # ==========================================
    # LOGGING
    # ==========================================

    def _log_action(self, action_type: str, data: Dict):
        """Log an action for audit trail."""
        log_path = Path("/home/abdullahasim/Jarvis AI/data/auto_agent_log.json")
        log_path.parent.mkdir(parents=True, exist_ok=True)

        log_entry = {
            "action": action_type,
            "data": data,
            "timestamp": datetime.now().isoformat()
        }

        # Append to log file
        logs = []
        if log_path.exists():
            with open(log_path, "r") as f:
                logs = json.load(f)

        logs.append(log_entry)

        # Keep only last 1000 entries
        if len(logs) > 1000:
            logs = logs[-1000:]

        with open(log_path, "w") as f:
            json.dump(logs, f, indent=2)

    def get_action_log(self, limit: int = 50) -> List[Dict]:
        """Get recent action log."""
        log_path = Path("/home/abdullahasim/Jarvis AI/data/auto_agent_log.json")
        if log_path.exists():
            with open(log_path, "r") as f:
                logs = json.load(f)
            return logs[-limit:]
        return []

    # ==========================================
    # STATUS & CONFIG
    # ==========================================

    def get_status(self) -> Dict:
        """Get auto agent status."""
        return {
            "running": self.running,
            "auto_reply_email": self.config.get("auto_reply_email", True),
            "auto_reply_whatsapp": self.config.get("auto_reply_whatsapp", True),
            "pending_emails": len(self.pending_emails),
            "pending_whatsapp": len(self.pending_whatsapp),
            "check_interval": self.config.get("check_interval", 30)
        }

    def update_config(self, updates: Dict) -> Dict:
        """Update auto agent configuration."""
        self.config.update(updates)
        self._save_config()
        return {"success": True, "config": self.config}

    def toggle_auto_reply(self, feature: str, enabled: bool) -> Dict:
        """Toggle auto-reply for email or WhatsApp."""
        if feature == "email":
            self.config["auto_reply_email"] = enabled
        elif feature == "whatsapp":
            self.config["auto_reply_whatsapp"] = enabled
        self._save_config()
        return {"success": True, "feature": feature, "enabled": enabled}


# Singleton instance
auto_agent = AutoAgent()
