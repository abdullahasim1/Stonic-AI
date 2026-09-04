import sqlite3
import os
import time
from typing import List, Dict, Optional

DB_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
DB_PATH = os.path.join(DB_DIR, "jarvis_memory.db")

class MemoryDB:
    """Persistent Long-Term Memory Engine for Jarvis AI using SQLite."""

    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self._init_tables()

    def _get_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_tables(self):
        with self._get_conn() as conn:
            cursor = conn.cursor()
            # 1. Chat History Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT DEFAULT 'default',
                    role TEXT NOT NULL,
                    message TEXT NOT NULL,
                    agent TEXT DEFAULT 'JARVIS',
                    timestamp REAL NOT NULL
                )
            """)
            # 2. User Facts & Long-term Preferences
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS user_facts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    key TEXT UNIQUE NOT NULL,
                    value TEXT NOT NULL,
                    category TEXT DEFAULT 'general',
                    updated_at REAL NOT NULL
                )
            """)
            # 3. Agent Task Executions
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS task_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    agent TEXT NOT NULL,
                    command TEXT NOT NULL,
                    result TEXT,
                    duration REAL,
                    timestamp REAL NOT NULL
                )
            """)
            conn.commit()

        # Seed initial core facts if empty
        if not self.get_fact("assistant_identity"):
            self.save_fact("assistant_identity", "Jarvis, advanced autonomous AI orchestrator in Stonic AI Command Center", "system")
            self.save_fact("user_name", "Commander Abdullah", "user")
            self.save_fact("preferred_language", "Bilingual (Roman Urdu and English)", "preference")
            self.save_fact("operating_system", "Ubuntu Linux (x86_64)", "system")

    # ---- CONVERSATION METHODS ----
    def save_message(self, role: str, message: str, agent: str = "JARVIS", session_id: str = "default"):
        with self._get_conn() as conn:
            conn.cursor().execute(
                "INSERT INTO conversations (session_id, role, message, agent, timestamp) VALUES (?, ?, ?, ?, ?)",
                (session_id, role, message, agent, time.time())
            )
            conn.commit()

    def get_recent_history(self, limit: int = 20, session_id: str = "default") -> List[Dict]:
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT role, message, agent, timestamp FROM conversations WHERE session_id = ? ORDER BY id DESC LIMIT ?",
                (session_id, limit)
            )
            rows = cursor.fetchall()
            history = [{"role": r["role"], "text": r["message"], "agent": r["agent"], "timestamp": r["timestamp"]} for r in reversed(rows)]
            return history

    def clear_history(self, session_id: str = "default"):
        with self._get_conn() as conn:
            conn.cursor().execute("DELETE FROM conversations WHERE session_id = ?", (session_id,))
            conn.commit()

    # ---- USER FACTS & PREFERENCES ----
    def save_fact(self, key: str, value: str, category: str = "general"):
        with self._get_conn() as conn:
            conn.cursor().execute(
                """INSERT INTO user_facts (key, value, category, updated_at)
                   VALUES (?, ?, ?, ?)
                   ON CONFLICT(key) DO UPDATE SET value = excluded.value, category = excluded.category, updated_at = excluded.updated_at""",
                (key.strip().lower(), value.strip(), category, time.time())
            )
            conn.commit()

    def get_fact(self, key: str) -> Optional[str]:
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT value FROM user_facts WHERE key = ?", (key.strip().lower(),))
            row = cursor.fetchone()
            return row["value"] if row else None

    def get_all_facts(self) -> List[Dict]:
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT key, value, category, updated_at FROM user_facts ORDER BY updated_at DESC")
            return [dict(r) for r in cursor.fetchall()]

    def search_facts(self, query: str) -> List[Dict]:
        with self._get_conn() as conn:
            cursor = conn.cursor()
            like_query = f"%{query.strip().lower()}%"
            cursor.execute("SELECT key, value FROM user_facts WHERE key LIKE ? OR value LIKE ?", (like_query, like_query))
            return [dict(r) for r in cursor.fetchall()]

    # ---- TASK LOGGING ----
    def log_task(self, agent: str, command: str, result: str, duration: float):
        with self._get_conn() as conn:
            conn.cursor().execute(
                "INSERT INTO task_history (agent, command, result, duration, timestamp) VALUES (?, ?, ?, ?, ?)",
                (agent, command, result, duration, time.time())
            )
            conn.commit()

    def get_task_history(self, limit: int = 30) -> List[Dict]:
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT agent, command, result, duration, timestamp FROM task_history ORDER BY id DESC LIMIT ?", (limit,))
            return [dict(r) for r in cursor.fetchall()]

# Singleton instance
memory_db = MemoryDB()

