"""Cost Tracker — LLM usage accounting + budget limit."""
import json
import os
import sqlite3
import time
from pathlib import Path
from typing import Dict, List, Optional

DATA_DIR = Path(__file__).parent.parent / "data"
DB_PATH = DATA_DIR / "llm_usage.db"
BUDGET_PATH = DATA_DIR / "cost_budget.json"

# Approx USD per 1M tokens (prompt+completion averaged) — override via env if needed
PRICING_PER_1M = {
    "groq": 0.05,
    "gemini": 0.10,
    "openai": 0.15,
    "freellm": 0.0,
    "unknown": 0.05,
}


class CostTracker:
    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._budget = self._load_budget()
        self._ensure()

    def _ensure(self):
        with self._conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS usage (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    provider TEXT NOT NULL,
                    model TEXT DEFAULT '',
                    prompt_chars INTEGER DEFAULT 0,
                    completion_chars INTEGER DEFAULT 0,
                    cost_usd REAL DEFAULT 0,
                    ts REAL NOT NULL
                )
            """)
            conn.commit()

    def _conn(self):
        conn = sqlite3.connect(str(self.db_path), timeout=30)
        conn.row_factory = sqlite3.Row
        return conn

    def _load_budget(self) -> Dict:
        try:
            if BUDGET_PATH.exists():
                return json.loads(BUDGET_PATH.read_text())
        except Exception:
            pass
        return {"daily_limit_usd": float(os.environ.get("LLM_DAILY_BUDGET", "0") or 0)}

    def _save_budget(self):
        try:
            BUDGET_PATH.write_text(json.dumps(self._budget, indent=2))
        except Exception:
            pass

    @staticmethod
    def estimate_tokens(chars: int) -> int:
        return max(0, int(chars / 4))

    @staticmethod
    def estimate_cost(provider: str, prompt_chars: int, completion_chars: int) -> float:
        rate = PRICING_PER_1M.get((provider or "unknown").lower(), PRICING_PER_1M["unknown"])
        tokens = CostTracker.estimate_tokens(prompt_chars + completion_chars)
        return round(tokens * rate / 1_000_000, 8)

    def record(self, provider: str, model: str = "", prompt_chars: int = 0, completion_chars: int = 0) -> Dict:
        cost = self.estimate_cost(provider, prompt_chars, completion_chars)
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO usage (provider, model, prompt_chars, completion_chars, cost_usd, ts) VALUES (?, ?, ?, ?, ?, ?)",
                (provider, model, prompt_chars, completion_chars, cost, time.time()),
            )
            conn.commit()
        return {"provider": provider, "cost_usd": cost}

    def today_cost(self) -> float:
        midnight = time.time() - (time.time() % 86400)
        with self._conn() as conn:
            row = conn.execute(
                "SELECT COALESCE(SUM(cost_usd), 0) as c FROM usage WHERE ts >= ?", (midnight,)
            ).fetchone()
            return float(row["c"] or 0)

    def over_budget(self) -> bool:
        limit = float(self._budget.get("daily_limit_usd") or 0)
        if limit <= 0:
            return False
        return self.today_cost() >= limit

    def summary(self, days: int = 7) -> Dict:
        cutoff = time.time() - days * 86400
        with self._conn() as conn:
            total = conn.execute(
                "SELECT COALESCE(SUM(cost_usd),0) as c, COUNT(*) as n FROM usage WHERE ts >= ?", (cutoff,)
            ).fetchone()
            by_provider = conn.execute(
                """SELECT provider, COALESCE(SUM(cost_usd),0) as cost, COUNT(*) as calls
                   FROM usage WHERE ts >= ? GROUP BY provider ORDER BY cost DESC""",
                (cutoff,),
            ).fetchall()
            recent = conn.execute(
                "SELECT provider, model, cost_usd, ts FROM usage ORDER BY id DESC LIMIT 20"
            ).fetchall()
        return {
            "days": days,
            "total_cost_usd": round(float(total["c"] or 0), 6),
            "total_calls": int(total["n"] or 0),
            "today_cost_usd": round(self.today_cost(), 6),
            "daily_limit_usd": float(self._budget.get("daily_limit_usd") or 0),
            "over_budget": self.over_budget(),
            "by_provider": [dict(r) for r in by_provider],
            "recent": [dict(r) for r in recent],
        }

    def set_budget(self, daily_limit_usd: float) -> Dict:
        self._budget["daily_limit_usd"] = max(0.0, float(daily_limit_usd))
        self._save_budget()
        return self._budget


cost_tracker = CostTracker()
