# Chat Memory Feature
from typing import Dict
from services.super_features.base import get_db

class ChatMemory:
    def __init__(self):
        self.max_history = 100

    def save(self, role: str, content: str, session_id: str = "default") -> Dict:
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute("INSERT INTO chat_history (role, content, session_id) VALUES (?, ?, ?)", (role, content, session_id))
            conn.commit()
            msg_id = c.lastrowid
            conn.close()
            return {"success": True, "id": msg_id}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_history(self, session_id: str = "default", limit: int = 50) -> list:
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute("SELECT * FROM chat_history WHERE session_id = ? ORDER BY id DESC LIMIT ?", (session_id, limit))
            rows = c.fetchall()
            conn.close()
            return [dict(r) for r in reversed(rows)]
        except Exception:
            return []

    def search(self, query: str) -> list:
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute("SELECT * FROM chat_history WHERE content LIKE ? ORDER BY id DESC LIMIT 20", (f"%{query}%",))
            rows = c.fetchall()
            conn.close()
            return [dict(r) for r in rows]
        except Exception:
            return []

    def get_stats(self) -> Dict:
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute("SELECT COUNT(*) as total FROM chat_history")
            total = c.fetchone()["total"]
            conn.close()
            return {"total_messages": total}
        except Exception:
            return {"total_messages": 0}
