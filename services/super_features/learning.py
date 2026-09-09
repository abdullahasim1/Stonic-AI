# Learning Dashboard Feature
from typing import Dict
from services.super_features.base import get_db

class LearningDashboard:
    def get_score(self) -> Dict:
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute("SELECT SUM(value) as total_score FROM learning_stats WHERE metric = 'score'")
            row = c.fetchone()
            score = row["total_score"] if row and row["total_score"] else 0
            conn.close()
            return {"success": True, "score": round(score, 1)}
        except Exception:
            return {"success": True, "score": 0}

    def record_score(self, value: float) -> Dict:
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute("INSERT INTO learning_stats (metric, value) VALUES ('score', ?)", (value,))
            conn.commit()
            conn.close()
            return {"success": True}
        except Exception as e:
            return {"success": False, "error": str(e)}
