# Daily Report Feature
import json
from typing import Dict
from services.super_features.base import get_db

class DailyReport:
    def generate(self) -> Dict:
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute("SELECT COUNT(*) as total FROM tasks")
            tasks = c.fetchone()["total"]
            c.execute("SELECT COUNT(*) as completed FROM tasks WHERE status = 'completed'")
            completed = c.fetchone()["completed"]
            c.execute("SELECT COUNT(*) as total FROM chat_history")
            chats = c.fetchone()["total"]
            conn.close()
            score = round((completed / max(1, tasks)) * 100)
            return {
                "success": True,
                "report": {
                    "total_tasks": tasks,
                    "completed_tasks": completed,
                    "total_chats": chats,
                    "productivity_score": score,
                    "summary": f"You completed {completed} of {tasks} tasks today."
                }
            }
        except Exception:
            return {"success": True, "report": {"total_tasks": 0, "completed_tasks": 0, "productivity_score": 0}}
