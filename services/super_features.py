"""
services/super_features.py
==========================
Super Features Pack - AI Memory, Smart Replies, Voice History, Learning Dashboard
"""

import os
import json
import sqlite3
from pathlib import Path
from typing import Dict, List
from datetime import datetime, timedelta
import secrets

PROJECT_ROOT = Path(__file__).parent.parent
DB_PATH = PROJECT_ROOT / "data" / "super_features.db"


def get_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


_VAULT_KEY_FILE = PROJECT_ROOT / "data" / ".vault_passwords.key"


def _vault_fernet():
    """Fernet instance for the password vault.

    Key comes from the PASSWORD_VAULT_KEY env var; if unset, a key is
    generated once and stored at data/.vault_passwords.key (mode 0o600,
    gitignored via data/.vault_*). Passwords are ENCRYPTED (retrievable),
    never hashed — the old unsalted-SHA-256 column is no longer written.
    """
    from cryptography.fernet import Fernet
    key = os.environ.get("PASSWORD_VAULT_KEY", "").strip()
    if not key:
        _VAULT_KEY_FILE.parent.mkdir(parents=True, exist_ok=True)
        if _VAULT_KEY_FILE.exists():
            key = _VAULT_KEY_FILE.read_text().strip()
        else:
            key = Fernet.generate_key().decode()
            fd = os.open(str(_VAULT_KEY_FILE), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w") as f:
                f.write(key)
    return Fernet(key.encode())


def _ensure_passwords_schema(conn):
    """Add the password_enc column to older databases (idempotent)."""
    cols = [r[1] for r in conn.execute("PRAGMA table_info(passwords)").fetchall()]
    if "password_enc" not in cols:
        conn.execute("ALTER TABLE passwords ADD COLUMN password_enc TEXT")
        conn.commit()


def init_super_features_db():
    conn = get_db()
    c = conn.cursor()

    # Chat history table
    c.execute("""CREATE TABLE IF NOT EXISTS chat_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        role TEXT NOT NULL,
        content TEXT NOT NULL,
        timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
        session_id TEXT,
        sentiment TEXT,
        tokens_used INTEGER DEFAULT 0
    )""")

    # Smart replies table
    c.execute("""CREATE TABLE IF NOT EXISTS smart_replies (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        context TEXT NOT NULL,
        replies TEXT NOT NULL,
        usage_count INTEGER DEFAULT 0,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )""")

    # Voice command history
    c.execute("""CREATE TABLE IF NOT EXISTS voice_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        command TEXT NOT NULL,
        response TEXT,
        timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
        duration_ms INTEGER DEFAULT 0,
        success INTEGER DEFAULT 1
    )""")

    # Learning analytics
    c.execute("""CREATE TABLE IF NOT EXISTS learning_stats (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        metric TEXT NOT NULL,
        value REAL DEFAULT 0,
        date TEXT DEFAULT CURRENT_TIMESTAMP
    )""")

    # Tasks table
    c.execute("""CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        description TEXT,
        priority TEXT DEFAULT 'medium',
        status TEXT DEFAULT 'pending',
        due_date TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        completed_at TEXT,
        tags TEXT DEFAULT '[]'
    )""")

    # Activity log
    c.execute("""CREATE TABLE IF NOT EXISTS activity_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        activity_type TEXT NOT NULL,
        details TEXT,
        timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
        duration_seconds INTEGER DEFAULT 0
    )""")

    # Password vault
    c.execute("""CREATE TABLE IF NOT EXISTS passwords (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        site TEXT NOT NULL,
        username TEXT,
        password_hash TEXT NOT NULL,
        notes TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        last_used TEXT
    )""")
    _ensure_passwords_schema(conn)

    conn.commit()
    conn.close()


init_super_features_db()


# ==========================================
# 1. AI MEMORY CHAT HISTORY
# ==========================================

class ChatMemory:
    """Save and retrieve chat history from memory brain."""

    def __init__(self):
        self.max_history = 100

    def save_message(self, role: str, content: str, session_id: str = "default") -> Dict:
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute(
                "INSERT INTO chat_history (role, content, session_id) VALUES (?, ?, ?)",
                (role, content, session_id)
            )
            conn.commit()
            msg_id = c.lastrowid
            conn.close()
            return {"success": True, "id": msg_id}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_history(self, session_id: str = "default", limit: int = 50) -> Dict:
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute(
                "SELECT * FROM chat_history WHERE session_id = ? ORDER BY id DESC LIMIT ?",
                (session_id, limit)
            )
            rows = c.fetchall()
            conn.close()
            messages = [dict(r) for r in reversed(rows)]
            return {"success": True, "messages": messages, "count": len(messages)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def search_chats(self, query: str) -> Dict:
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute(
                "SELECT * FROM chat_history WHERE content LIKE ? ORDER BY id DESC LIMIT 20",
                (f"%{query}%",)
            )
            rows = c.fetchall()
            conn.close()
            return {"success": True, "results": [dict(r) for r in rows]}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_chat_stats(self) -> Dict:
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute("SELECT COUNT(*) as total FROM chat_history")
            total = c.fetchone()["total"]
            c.execute("SELECT COUNT(DISTINCT session_id) as sessions FROM chat_history")
            sessions = c.fetchone()["sessions"]
            c.execute(
                "SELECT role, COUNT(*) as count FROM chat_history GROUP BY role"
            )
            by_role = {r["role"]: r["count"] for r in c.fetchall()}
            conn.close()
            return {
                "success": True,
                "total_messages": total,
                "total_sessions": sessions,
                "by_role": by_role
            }
        except Exception as e:
            return {"success": False, "error": str(e)}


chat_memory = ChatMemory()


# ==========================================
# 2. SMART REPLY SUGGESTIONS
# ==========================================

class SmartReplies:
    """Generate contextual quick reply suggestions."""

    TEMPLATES = {
        "greeting": [
            "Hey! Kaise ho?",
            "Hello! Kya haal hai?",
            "Hi! Sab theek?"
        ],
        "question": [
            "Haan, bilkul!",
            "Nahi, mujhe nahi pata",
            "Sochta hoon..."
        ],
        "thanks": [
            "Welcome!",
            "Koi baat nahi!",
            "Anytime!"
        ],
        "farewell": [
            "Allah hafiz!",
            "Bye! Phir milte hain",
            "Alvida!"
        ],
        "weather": [
            "Aaj mausam kaisa hai?",
            "Kal barish hogi kya?",
            "Temperature kitna hai?"
        ],
        "default": [
            "Samajh gaya",
            "Theek hai",
            "Aage batao"
        ]
    }

    def get_suggestions(self, context: str) -> Dict:
        try:
            context_lower = context.lower()
            if any(w in context_lower for w in ["hello", "hi", "hey", "salaam"]):
                category = "greeting"
            elif any(w in context_lower for w in ["?", "kya", "kaise", "kahan"]):
                category = "question"
            elif any(w in context_lower for w in ["thanks", "shukriya", "meherbani"]):
                category = "thanks"
            elif any(w in context_lower for w in ["bye", "alvida", "allah hafiz"]):
                category = "farewell"
            elif any(w in context_lower for w in ["weather", "mausam", "barish", "temperature"]):
                category = "weather"
            else:
                category = "default"

            suggestions = self.TEMPLATES.get(category, self.TEMPLATES["default"])
            return {"success": True, "suggestions": suggestions, "category": category}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def save_custom_reply(self, context: str, replies: List[str]) -> Dict:
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute(
                "INSERT INTO smart_replies (context, replies) VALUES (?, ?)",
                (context, json.dumps(replies))
            )
            conn.commit()
            conn.close()
            return {"success": True}
        except Exception as e:
            return {"success": False, "error": str(e)}


smart_replies = SmartReplies()


# ==========================================
# 3. VOICE COMMAND HISTORY
# ==========================================

class VoiceHistory:
    """Track and repeat voice commands."""

    def __init__(self):
        pass

    def save_command(self, command: str, response: str = "", duration_ms: int = 0, success: bool = True) -> Dict:
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute(
                "INSERT INTO voice_history (command, response, duration_ms, success) VALUES (?, ?, ?, ?)",
                (command, response, duration_ms, 1 if success else 0)
            )
            conn.commit()
            conn.close()
            return {"success": True}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_history(self, limit: int = 20) -> Dict:
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute("SELECT * FROM voice_history ORDER BY id DESC LIMIT ?", (limit,))
            rows = c.fetchall()
            conn.close()
            return {"success": True, "commands": [dict(r) for r in rows]}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_frequent_commands(self, limit: int = 10) -> Dict:
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute(
                """SELECT command, COUNT(*) as count, 
                   AVG(duration_ms) as avg_duration,
                   SUM(CASE WHEN success=1 THEN 1 ELSE 0 END) as success_count
                   FROM voice_history 
                   GROUP BY command 
                   ORDER BY count DESC LIMIT ?""",
                (limit,)
            )
            rows = c.fetchall()
            conn.close()
            return {"success": True, "frequent": [dict(r) for r in rows]}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def repeat_last(self) -> Dict:
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute("SELECT * FROM voice_history ORDER BY id DESC LIMIT 1")
            row = c.fetchone()
            conn.close()
            if row:
                return {"success": True, "command": dict(row)}
            return {"success": False, "error": "No commands found"}
        except Exception as e:
            return {"success": False, "error": str(e)}


voice_history = VoiceHistory()


# ==========================================
# 4. AI LEARNING DASHBOARD
# ==========================================

class LearningDashboard:
    """Track AI learning progress and analytics."""

    def __init__(self):
        pass

    def log_metric(self, metric: str, value: float) -> Dict:
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute(
                "INSERT INTO learning_stats (metric, value) VALUES (?, ?)",
                (metric, value)
            )
            conn.commit()
            conn.close()
            return {"success": True}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_metrics(self, days: int = 7) -> Dict:
        try:
            conn = get_db()
            c = conn.cursor()
            since = (datetime.now() - timedelta(days=days)).isoformat()
            c.execute(
                "SELECT metric, AVG(value) as avg_value, COUNT(*) as samples FROM learning_stats WHERE timestamp > ? GROUP BY metric",
                (since,)
            )
            rows = c.fetchall()
            conn.close()
            metrics = {r["metric"]: {"avg": r["avg_value"], "samples": r["samples"]} for r in rows}
            return {"success": True, "metrics": metrics, "period_days": days}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_learning_score(self) -> Dict:
        try:
            conn = get_db()
            c = conn.cursor()

            c.execute("SELECT COUNT(*) as total FROM chat_history")
            total_chats = c.fetchone()["total"]

            c.execute("SELECT COUNT(*) as total FROM voice_history")
            total_voice = c.fetchone()["total"]

            c.execute("SELECT COUNT(*) as total FROM tasks WHERE status='completed'")
            completed_tasks = c.fetchone()["total"]

            score = min(100, (total_chats * 2) + (total_voice * 3) + (completed_tasks * 5))

            conn.close()
            return {
                "success": True,
                "score": score,
                "total_chats": total_chats,
                "total_voice_commands": total_voice,
                "completed_tasks": completed_tasks,
                "level": "Beginner" if score < 20 else "Intermediate" if score < 50 else "Advanced" if score < 80 else "Expert"
            }
        except Exception as e:
            return {"success": False, "error": str(e)}


learning_dashboard = LearningDashboard()


# ==========================================
# 35. TASK MANAGER
# ==========================================

class TaskManager:
    """Simple task manager with priorities."""

    def __init__(self):
        pass

    def create_task(self, title: str, description: str = "", priority: str = "medium", due_date: str = "", tags: List[str] = None) -> Dict:
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute(
                "INSERT INTO tasks (title, description, priority, due_date, tags) VALUES (?, ?, ?, ?, ?)",
                (title, description, priority, due_date, json.dumps(tags or []))
            )
            conn.commit()
            task_id = c.lastrowid
            conn.close()
            return {"success": True, "task_id": task_id, "title": title}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_tasks(self, status: str = None, priority: str = None) -> Dict:
        try:
            conn = get_db()
            c = conn.cursor()
            query = "SELECT * FROM tasks WHERE 1=1"
            params = []
            if status:
                query += " AND status = ?"
                params.append(status)
            if priority:
                query += " AND priority = ?"
                params.append(priority)
            query += " ORDER BY CASE priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 WHEN 'low' THEN 3 END, created_at DESC"
            c.execute(query, params)
            rows = c.fetchall()
            conn.close()
            return {"success": True, "tasks": [dict(r) for r in rows]}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def complete_task(self, task_id: int) -> Dict:
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute(
                "UPDATE tasks SET status='completed', completed_at=? WHERE id=?",
                (datetime.now().isoformat(), task_id)
            )
            conn.commit()
            conn.close()
            return {"success": True}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def delete_task(self, task_id: int) -> Dict:
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute("DELETE FROM tasks WHERE id=?", (task_id,))
            conn.commit()
            conn.close()
            return {"success": True}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_task_stats(self) -> Dict:
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute("SELECT COUNT(*) as total FROM tasks")
            total = c.fetchone()["total"]
            c.execute("SELECT COUNT(*) as completed FROM tasks WHERE status='completed'")
            completed = c.fetchone()["completed"]
            c.execute("SELECT COUNT(*) as pending FROM tasks WHERE status='pending'")
            pending = c.fetchone()["pending"]
            c.execute("SELECT COUNT(*) as high FROM tasks WHERE priority='high' AND status='pending'")
            high = c.fetchone()["high"]
            conn.close()
            return {
                "success": True,
                "total": total,
                "completed": completed,
                "pending": pending,
                "high_priority": high
            }
        except Exception as e:
            return {"success": False, "error": str(e)}


task_manager = TaskManager()


# ==========================================
# 21. DAILY REPORT AUTO-GENERATE
# ==========================================

class DailyReport:
    """Auto-generate daily activity reports."""

    def __init__(self):
        pass

    def generate_report(self) -> Dict:
        try:
            conn = get_db()
            c = conn.cursor()
            today = datetime.now().strftime("%Y-%m-%d")

            c.execute("SELECT COUNT(*) as count FROM chat_history WHERE DATE(timestamp)=?", (today,))
            chats_today = c.fetchone()["count"]

            c.execute("SELECT COUNT(*) as count FROM voice_history WHERE DATE(timestamp)=?", (today,))
            voice_today = c.fetchone()["count"]

            c.execute("SELECT COUNT(*) as count FROM tasks WHERE DATE(created_at)=?", (today,))
            tasks_today = c.fetchone()["count"]

            c.execute("SELECT COUNT(*) as count FROM tasks WHERE status='completed' AND DATE(completed_at)=?", (today,))
            completed_today = c.fetchone()["count"]

            conn.close()

            report = {
                "date": today,
                "summary": {
                    "chat_messages": chats_today,
                    "voice_commands": voice_today,
                    "tasks_created": tasks_today,
                    "tasks_completed": completed_today
                },
                "productivity_score": min(100, (completed_today * 20) + (chats_today * 2) + (voice_today * 3)),
                "highlights": []
            }

            if completed_today > 0:
                report["highlights"].append(f"Completed {completed_today} tasks")
            if chats_today > 10:
                report["highlights"].append("Active chat session")
            if voice_today > 5:
                report["highlights"].append("Heavy voice usage")

            return {"success": True, "report": report}
        except Exception as e:
            return {"success": False, "error": str(e)}


daily_report = DailyReport()


# ==========================================
# 27. PASSWORD GENERATOR
# ==========================================

class PasswordGenerator:
    """Generate and store strong passwords."""

    def __init__(self):
        pass

    def generate(self, length: int = 16, include_symbols: bool = True) -> Dict:
        try:
            try:
                length = int(length)
            except (TypeError, ValueError):
                return {"success": False, "error": "length must be an integer"}
            length = max(1, min(128, length))  # clamp: 1..128
            chars = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
            if include_symbols:
                chars += "!@#$%^&*()_+-=[]{}|;:,.<>?"

            password = "".join(secrets.choice(chars) for _ in range(length))
            strength = "Weak" if length < 8 else "Medium" if length < 12 else "Strong"

            return {
                "success": True,
                "password": password,
                "length": length,
                "strength": strength
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def save_password(self, site: str, username: str, password: str, notes: str = "") -> Dict:
        try:
            if not site or not password:
                return {"success": False, "error": "site and password required"}
            fernet = _vault_fernet()
            enc = fernet.encrypt(password.encode()).decode()
            conn = get_db()
            _ensure_passwords_schema(conn)
            c = conn.cursor()
            c.execute(
                "INSERT INTO passwords (site, username, password_hash, password_enc, notes) VALUES (?, ?, ?, ?, ?)",
                (site, username, "", enc, notes)  # password_hash legacy col: no longer written
            )
            conn.commit()
            conn.close()
            return {"success": True}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_password(self, site: str) -> Dict:
        """Retrieve (decrypt) the most recently saved password for a site."""
        try:
            fernet = _vault_fernet()
            conn = get_db()
            _ensure_passwords_schema(conn)
            c = conn.cursor()
            c.execute(
                "SELECT username, password_enc, notes FROM passwords WHERE site = ? ORDER BY id DESC LIMIT 1",
                (site,),
            )
            row = c.fetchone()
            conn.close()
            if not row or not row["password_enc"]:
                return {"success": False, "error": "no saved password for this site"}
            return {
                "success": True,
                "site": site,
                "username": row["username"],
                "password": fernet.decrypt(row["password_enc"].encode()).decode(),
                "notes": row["notes"],
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_saved_sites(self) -> Dict:
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute("SELECT id, site, username, created_at FROM passwords ORDER BY site")
            rows = c.fetchall()
            conn.close()
            return {"success": True, "sites": [dict(r) for r in rows]}
        except Exception as e:
            return {"success": False, "error": str(e)}


password_generator = PasswordGenerator()


# ==========================================
# 31. IMAGE GENERATION (AI)
# ==========================================

class ImageGenerator:
    """Generate images using AI (text-to-image)."""

    def __init__(self):
        pass

    def generate_prompt(self, description: str) -> Dict:
        try:
            enhanced = f"High quality, detailed, professional: {description}"
            return {"success": True, "prompt": enhanced, "original": description}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_suggestions(self, style: str = "general") -> Dict:
        styles = {
            "general": ["A futuristic cityscape", "A serene mountain landscape", "Abstract digital art", "A cyberpunk character"],
            "photo": ["Professional portrait", "Landscape photography", "Macro photography", "Street photography"],
            "art": ["Oil painting style", "Watercolor illustration", "Pixel art", "Digital concept art"]
        }
        return {"success": True, "suggestions": styles.get(style, styles["general"])}


image_generator = ImageGenerator()


# ==========================================
# 32. DOCUMENT SUMMARY
# ==========================================

class DocumentSummarizer:
    """Summarize documents using AI."""

    def __init__(self):
        pass

    def summarize_text(self, text: str, max_length: int = 200) -> Dict:
        try:
            sentences = text.replace("\n", " ").split(". ")
            summary = ". ".join(sentences[:3])
            if len(summary) > max_length:
                summary = summary[:max_length] + "..."

            word_count = len(text.split())
            return {
                "success": True,
                "summary": summary,
                "original_words": word_count,
                "summary_words": len(summary.split())
            }
        except Exception as e:
            return {"success": False, "error": str(e)}


doc_summarizer = DocumentSummarizer()


# ==========================================
# 38. NOTIFICATION CENTER
# ==========================================

class NotificationCenter:
    """Centralized notification management."""

    def __init__(self):
        self.notifications = []

    def add(self, title: str, message: str, category: str = "info", priority: str = "normal") -> Dict:
        notif = {
            "id": len(self.notifications) + 1,
            "title": title,
            "message": message,
            "category": category,
            "priority": priority,
            "timestamp": datetime.now().isoformat(),
            "read": False
        }
        self.notifications.append(notif)
        return {"success": True, "notification": notif}

    def get_all(self, unread_only: bool = False) -> Dict:
        notifs = self.notifications
        if unread_only:
            notifs = [n for n in notifs if not n["read"]]
        return {"success": True, "notifications": notifs, "count": len(notifs)}

    def mark_read(self, notif_id: int) -> Dict:
        for n in self.notifications:
            if n["id"] == notif_id:
                n["read"] = True
                return {"success": True}
        return {"success": False, "error": "Not found"}

    def clear(self) -> Dict:
        self.notifications = []
        return {"success": True}


notification_center = NotificationCenter()


# ==========================================
# 29. ACTIVITY MONITOR
# ==========================================

class ActivityMonitor:
    """Track user activity and screen time."""

    def __init__(self):
        pass

    def log_activity(self, activity_type: str, details: str = "", duration: int = 0) -> Dict:
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute(
                "INSERT INTO activity_log (activity_type, details, duration_seconds) VALUES (?, ?, ?)",
                (activity_type, details, duration)
            )
            conn.commit()
            conn.close()
            return {"success": True}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_today_activity(self) -> Dict:
        try:
            conn = get_db()
            c = conn.cursor()
            today = datetime.now().strftime("%Y-%m-%d")
            c.execute(
                "SELECT activity_type, COUNT(*) as count, SUM(duration_seconds) as total_duration FROM activity_log WHERE DATE(timestamp)=? GROUP BY activity_type",
                (today,)
            )
            rows = c.fetchall()
            conn.close()
            return {"success": True, "activities": [dict(r) for r in rows]}
        except Exception as e:
            return {"success": False, "error": str(e)}


activity_monitor = ActivityMonitor()


# ==========================================
# 5. APP USAGE TRACKER
# ==========================================

class AppUsageTracker:
    """Track phone app usage via ADB."""

    def __init__(self):
        pass

    def get_usage(self) -> Dict:
        try:
            import subprocess
            result = subprocess.run(
                ["adb", "shell", "dumpsys", "usagestats"],
                capture_output=True, text=True, timeout=10
            )
            apps = []
            for line in result.stdout.split("\n"):
                if "package=" in line:
                    pkg = line.split("package=")[1].split()[0] if "package=" in line else ""
                    if pkg and pkg not in [a["package"] for a in apps]:
                        apps.append({"package": pkg, "usage_time": 0})
            return {"success": True, "apps": apps[:20], "total": len(apps)}
        except Exception as e:
            return {"success": False, "error": str(e), "apps": []}


app_usage_tracker = AppUsageTracker()


# ==========================================
# 6. CALL LOG INTEGRATION
# ==========================================

class CallLogIntegration:
    """Get recent and missed calls from phone."""

    def __init__(self):
        pass

    def get_recent_calls(self, limit: int = 10) -> Dict:
        try:
            import subprocess
            result = subprocess.run(
                ["adb", "shell", "content", "query", "--uri", "content://call_log/calls",
                 "--sort", "date DESC", "--projection", "number:name:type:date:duration"],
                capture_output=True, text=True, timeout=10
            )
            calls = []
            for line in result.stdout.split("\n"):
                if "Row:" in line:
                    calls.append({"raw": line})
            return {"success": True, "calls": calls[:limit], "count": len(calls)}
        except Exception as e:
            return {"success": False, "error": str(e), "calls": []}


call_log = CallLogIntegration()


# ==========================================
# 7. SMS AUTOMATION
# ==========================================

class SMSAutomation:
    """Send and read SMS via ADB."""

    def __init__(self):
        pass

    def send_sms(self, number: str, message: str) -> Dict:
        try:
            import subprocess
            subprocess.run(
                ["adb", "shell", "am", "start", "-a", "android.intent.action.SENDTO",
                 "-d", f"sms:{number}", "--es", "sms_body", message, "--ez", "exit_on_sent", "true"],
                capture_output=True, text=True, timeout=10
            )
            return {"success": True, "number": number, "message": message}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_recent_sms(self, limit: int = 10) -> Dict:
        try:
            import subprocess
            result = subprocess.run(
                ["adb", "shell", "content", "query", "--uri", "content://sms/inbox",
                 "--sort", "date DESC", "--projection", "address:body:date:read"],
                capture_output=True, text=True, timeout=10
            )
            messages = []
            for line in result.stdout.split("\n"):
                if "Row:" in line:
                    messages.append({"raw": line})
            return {"success": True, "messages": messages[:limit]}
        except Exception as e:
            return {"success": False, "error": str(e)}


sms_automation = SMSAutomation()


# ==========================================
# 8. BATTERY OPTIMIZER
# ==========================================

class BatteryOptimizer:
    """Monitor and optimize phone battery."""

    def __init__(self):
        pass

    def get_battery_status(self) -> Dict:
        try:
            import subprocess
            result = subprocess.run(
                ["adb", "shell", "dumpsys", "battery"],
                capture_output=True, text=True, timeout=10
            )
            info = {}
            for line in result.stdout.split("\n"):
                if ":" in line:
                    key, val = line.strip().split(":", 1)
                    info[key.strip()] = val.strip()

            level = int(info.get("level", 0))
            status = info.get("status", "Unknown")
            temp = info.get("temperature", "N/A")

            tips = []
            if level < 20:
                tips.append("Battery low! Activate power saving mode")
            if level < 50:
                tips.append("Reduce screen brightness")
            if temp != "N/A" and int(temp) > 350:
                tips.append("Phone is overheating - let it cool down")

            return {
                "success": True,
                "level": level,
                "status": status,
                "temperature": temp,
                "plugged": info.get("plugged", "N/A"),
                "tips": tips
            }
        except Exception as e:
            return {"success": False, "error": str(e)}


battery_optimizer = BatteryOptimizer()


# ==========================================
# 9. PHOTO SYNC
# ==========================================

class PhotoSync:
    """Sync phone photos to PC."""

    def __init__(self):
        self.sync_dir = Path(__file__).parent.parent / "data" / "photos"
        self.sync_dir.mkdir(parents=True, exist_ok=True)

    def get_recent_photos(self, limit: int = 10) -> Dict:
        try:
            import subprocess
            result = subprocess.run(
                ["adb", "shell", "ls", "-t", "/sdcard/DCIM/Camera/"],
                capture_output=True, text=True, timeout=10
            )
            files = [f.strip() for f in result.stdout.strip().split("\n") if f.strip()]
            return {"success": True, "photos": files[:limit], "total": len(files)}
        except Exception as e:
            return {"success": False, "error": str(e), "photos": []}

    def pull_photo(self, filename: str) -> Dict:
        try:
            import subprocess
            remote = f"/sdcard/DCIM/Camera/{filename}"
            local = str(self.sync_dir / filename)
            subprocess.run(
                ["adb", "pull", remote, local],
                capture_output=True, text=True, timeout=30
            )
            return {"success": True, "local_path": local, "filename": filename}
        except Exception as e:
            return {"success": False, "error": str(e)}


photo_sync = PhotoSync()


# ==========================================
# 10. LOCATION TRACKER
# ==========================================

class LocationTracker:
    """Get phone GPS location."""

    def __init__(self):
        pass

    def get_location(self) -> Dict:
        try:
            import subprocess
            result = subprocess.run(
                ["adb", "shell", "dumpsys", "location"],
                capture_output=True, text=True, timeout=10
            )
            lat, lng = None, None
            for line in result.stdout.split("\n"):
                if "last known locations" in line.lower() or "mLastLocation" in line:
                    if "lat" in line.lower():
                        parts = line.split("lat=")
                        if len(parts) > 1:
                            lat = float(parts[1].split()[0].rstrip(","))
                    if "lng" in line.lower() or "lon" in line.lower():
                        parts = line.split("lng=") if "lng=" in line else line.split("lon=")
                        if len(parts) > 1:
                            lng = float(parts[1].split()[0].rstrip(","))

            if lat and lng:
                return {"success": True, "lat": lat, "lng": lng, "source": "gps"}
            return {"success": False, "error": "Location not available", "lat": None, "lng": None}
        except Exception as e:
            return {"success": False, "error": str(e)}


location_tracker = LocationTracker()


# ==========================================
# 11. TAB MANAGER
# ==========================================

class TabManager:
    """Manage browser tabs."""

    def __init__(self):
        pass

    def get_chrome_tabs(self) -> Dict:
        try:
            import subprocess
            result = subprocess.run(
                ["xdotool", "search", "--name", "Chrome"],
                capture_output=True, text=True, timeout=5
            )
            windows = [w.strip() for w in result.stdout.strip().split("\n") if w.strip()]
            return {"success": True, "windows": windows, "count": len(windows)}
        except Exception as e:
            return {"success": False, "error": str(e), "windows": []}


tab_manager = TabManager()


# ==========================================
# 16. YOUTUBE CONTROL
# ==========================================

class YouTubeControl:
    """Control YouTube playback via browser."""

    def __init__(self):
        pass

    def search_and_play(self, query: str) -> Dict:
        try:
            import webbrowser
            url = f"https://www.youtube.com/results?search_query={query.replace(' ', '+')}"
            webbrowser.open(url)
            return {"success": True, "query": query, "url": url}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def open_channel(self, channel: str) -> Dict:
        try:
            import webbrowser
            url = f"https://www.youtube.com/@{channel.replace(' ', '')}"
            webbrowser.open(url)
            return {"success": True, "channel": channel, "url": url}
        except Exception as e:
            return {"success": False, "error": str(e)}


youtube_control = YouTubeControl()
