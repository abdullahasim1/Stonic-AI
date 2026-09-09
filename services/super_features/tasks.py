# Task Manager Feature
import json
from typing import Dict, Optional
from services.super_features.base import get_db

class TaskManager:
    def get_all(self) -> list:
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute("SELECT * FROM tasks ORDER BY CASE priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END")
            rows = c.fetchall()
            conn.close()
            return [dict(r) for r in rows]
        except Exception:
            return []

    def create(self, data: Dict) -> Dict:
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute("INSERT INTO tasks (title, description, priority, due_date, tags) VALUES (?, ?, ?, ?, ?)",
                      (data.get("title", ""), data.get("description", ""), data.get("priority", "medium"),
                       data.get("due_date"), json.dumps(data.get("tags", []))))
            conn.commit()
            task_id = c.lastrowid
            conn.close()
            return {"success": True, "id": task_id}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def update(self, task_id: str, data: Dict) -> Dict:
        try:
            conn = get_db()
            c = conn.cursor()
            fields = []
            values = []
            for key in ["title", "description", "priority", "status", "due_date"]:
                if key in data:
                    fields.append(f"{key} = ?")
                    values.append(data[key])
            if "completed" in data and data["completed"]:
                fields.append("completed_at = CURRENT_TIMESTAMP")
            if fields:
                values.append(task_id)
                c.execute(f"UPDATE tasks SET {', '.join(fields)} WHERE id = ?", values)
                conn.commit()
            conn.close()
            return {"success": True}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def delete(self, task_id: str) -> Dict:
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            conn.commit()
            conn.close()
            return {"success": True}
        except Exception as e:
            return {"success": False, "error": str(e)}
