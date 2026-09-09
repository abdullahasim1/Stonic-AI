# Notification Center Feature
from typing import Dict
from services.super_features.base import get_db

class NotificationCenter:
    def get_all(self, limit: int = 50) -> list:
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute("SELECT * FROM notifications ORDER BY id DESC LIMIT ?", (limit,))
            rows = c.fetchall()
            conn.close()
            return [dict(r) for r in rows]
        except Exception:
            return []

    def add(self, data: Dict) -> Dict:
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute("INSERT INTO notifications (title, message, type) VALUES (?, ?, ?)",
                      (data.get("title", ""), data.get("message", ""), data.get("type", "info")))
            conn.commit()
            conn.close()
            return {"success": True}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def mark_read(self, notif_id: int) -> Dict:
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute("UPDATE notifications SET read = 1 WHERE id = ?", (notif_id,))
            conn.commit()
            conn.close()
            return {"success": True}
        except Exception:
            return {"success": False}
