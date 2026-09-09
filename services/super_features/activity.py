# Activity Monitor Feature
from typing import Dict
from services.super_features.base import get_db

class ActivityMonitor:
    def log(self, activity_type: str, details: str = "", duration_seconds: int = 0) -> Dict:
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute("INSERT INTO activity_log (activity_type, details, duration_seconds) VALUES (?, ?, ?)",
                      (activity_type, details, duration_seconds))
            conn.commit()
            conn.close()
            return {"success": True}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_recent(self, limit: int = 20) -> list:
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute("SELECT * FROM activity_log ORDER BY id DESC LIMIT ?", (limit,))
            rows = c.fetchall()
            conn.close()
            return [dict(r) for r in rows]
        except Exception:
            return []
