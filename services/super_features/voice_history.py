# Voice History Feature
from typing import Dict
from services.super_features.base import get_db

class VoiceHistory:
    def save(self, command: str, response: str = "", duration_ms: int = 0, success: bool = True) -> Dict:
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute("INSERT INTO voice_history (command, response, duration_ms, success) VALUES (?, ?, ?, ?)",
                      (command, response, duration_ms, 1 if success else 0))
            conn.commit()
            conn.close()
            return {"success": True}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_history(self, limit: int = 20) -> list:
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute("SELECT * FROM voice_history ORDER BY id DESC LIMIT ?", (limit,))
            rows = c.fetchall()
            conn.close()
            return [dict(r) for r in rows]
        except Exception:
            return []

    def get_frequent(self, limit: int = 10) -> list:
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute("SELECT command, COUNT(*) as count FROM voice_history GROUP BY command ORDER BY count DESC LIMIT ?", (limit,))
            rows = c.fetchall()
            conn.close()
            return [dict(r) for r in rows]
        except Exception:
            return []
