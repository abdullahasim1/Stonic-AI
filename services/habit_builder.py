"""
Habit Builder Service — Habit tracking with streaks, reminders, and LLM-powered suggestions
"""

import json
import uuid
from pathlib import Path
from datetime import datetime, timedelta
from typing import Any, Optional
from dataclasses import dataclass, field, asdict
from collections import defaultdict

from services.config import config


@dataclass
class Habit:
    id: str
    name: str
    description: str = ""
    frequency: str = "daily"  # daily, weekly, custom
    target_count: int = 1
    current_streak: int = 0
    best_streak: int = 0
    completions: list[str] = field(default_factory=list)
    reminders: list[str] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class HabitBuilder:
    """Habit tracking with streak calculation and LLM-powered habit suggestions."""

    def __init__(self) -> None:
        self._data_path: Path = Path(__file__).parent.parent / "data" / "habits.json"
        self._habits: list[dict[str, Any]] = []
        self._load()

    def _load(self) -> None:
        try:
            if self._data_path.exists():
                with open(self._data_path) as f:
                    self._habits = json.load(f).get("habits", [])
        except Exception:
            self._habits = []

    def _save(self) -> None:
        try:
            self._data_path.parent.mkdir(exist_ok=True)
            with open(self._data_path, "w") as f:
                json.dump({"habits": self._habits}, f, indent=2)
        except Exception:
            pass

    def _get_habit(self, habit_id: str) -> Optional[dict[str, Any]]:
        for h in self._habits:
            if h["id"] == habit_id:
                return h
        return None

    def _recalculate_streak(self, habit: dict[str, Any]) -> None:
        """Recalculate current streak from completions."""
        if not habit.get("completions"):
            habit["current_streak"] = 0
            return
        dates = sorted(set(habit["completions"]))
        today = datetime.now().strftime("%Y-%m-%d")
        yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
        if today not in dates and yesterday not in dates:
            habit["current_streak"] = 0
            return
        streak = 1
        check = datetime.strptime(dates[-1], "%Y-%m-%d")
        for d in reversed(dates[:-1]):
            prev = datetime.strptime(d, "%Y-%m-%d")
            if (check - prev).days == 1:
                streak += 1
                check = prev
            else:
                break
        habit["current_streak"] = streak
        habit["best_streak"] = max(habit.get("best_streak", 0), streak)

    async def _llm_generate(self, prompt: str) -> Optional[str]:
        try:
            import httpx
            async with httpx.AsyncClient(timeout=20.0) as client:
                res = await client.post(
                    "http://localhost:8000/v1/chat/completions",
                    json={
                        "model": "groq",
                        "messages": [{"role": "user", "content": prompt}],
                        "temperature": 0.7,
                    },
                )
            if res.status_code == 200:
                return res.json()["choices"][0]["message"]["content"].strip()
        except Exception:
            pass
        return None

    def add_habit(
        self,
        name: str,
        frequency: str = "daily",
        target_count: int = 1,
        description: str = "",
        reminders: Optional[list[str]] = None,
    ) -> dict[str, Any]:
        """Create a new habit."""
        habit = {
            "id": uuid.uuid4().hex[:8],
            "name": name,
            "description": description,
            "frequency": frequency,
            "target_count": target_count,
            "current_streak": 0,
            "best_streak": 0,
            "completions": [],
            "reminders": reminders or [],
            "created_at": datetime.now().isoformat(),
        }
        self._habits.append(habit)
        self._save()
        return habit

    def complete_habit(self, habit_id: str, note: str = "") -> dict[str, Any]:
        """Mark a habit as completed for today."""
        habit = self._get_habit(habit_id)
        if not habit:
            return {"error": f"Habit {habit_id} not found"}
        today = datetime.now().strftime("%Y-%m-%d")
        if today in habit["completions"]:
            return {"message": "Already completed today", "habit": habit}
        habit["completions"].append(today)
        self._recalculate_streak(habit)
        self._save()
        return {"success": True, "habit": habit, "note": note}

    def list_habits(self) -> list[dict[str, Any]]:
        """Return all habits with streak info."""
        for h in self._habits:
            self._recalculate_streak(h)
        self._save()
        return self._habits

    def get_habit(self, habit_id: str) -> Optional[dict[str, Any]]:
        """Get habit details with history."""
        habit = self._get_habit(habit_id)
        if habit:
            self._recalculate_streak(habit)
        return habit

    def delete_habit(self, habit_id: str) -> bool:
        """Delete a habit."""
        habit = self._get_habit(habit_id)
        if not habit:
            return False
        self._habits.remove(habit)
        self._save()
        return True

    def get_streak(self, habit_id: str) -> dict[str, Any]:
        """Get current and best streak for a habit."""
        habit = self._get_habit(habit_id)
        if not habit:
            return {"error": f"Habit {habit_id} not found"}
        self._recalculate_streak(habit)
        self._save()
        return {
            "habit_id": habit_id,
            "name": habit["name"],
            "current_streak": habit["current_streak"],
            "best_streak": habit["best_streak"],
        }

    def get_completion_rate(self, habit_id: str, days: int = 30) -> dict[str, Any]:
        """Calculate completion percentage over N days."""
        habit = self._get_habit(habit_id)
        if not habit:
            return {"error": f"Habit {habit_id} not found"}
        cutoff = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
        completions_in_range = [c for c in habit["completions"] if c >= cutoff]
        if habit["frequency"] == "daily":
            expected = days
        elif habit["frequency"] == "weekly":
            expected = days // 7
        else:
            expected = days
        rate = (len(completions_in_range) / expected * 100) if expected > 0 else 0
        return {
            "habit_id": habit_id,
            "name": habit["name"],
            "completions": len(completions_in_range),
            "expected": expected,
            "rate_percent": round(rate, 1),
            "days_analyzed": days,
        }

    def get_daily_summary(self) -> dict[str, Any]:
        """Today's habit status."""
        today = datetime.now().strftime("%Y-%m-%d")
        done: list[dict[str, Any]] = []
        pending: list[dict[str, Any]] = []
        for h in self._habits:
            info = {"id": h["id"], "name": h["name"], "frequency": h["frequency"]}
            if today in h["completions"]:
                done.append(info)
            else:
                pending.append(info)
        return {
            "date": today,
            "completed": len(done),
            "pending": len(pending),
            "total": len(self._habits),
            "done": done,
            "pending_habits": pending,
        }

    def get_weekly_report(self) -> dict[str, Any]:
        """Last 7 days summary."""
        week_ago = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
        report: dict[str, Any] = {}
        for h in self._habits:
            completions = [c for c in h["completions"] if c >= week_ago]
            report[h["name"]] = {
                "completions": len(completions),
                "streak": h.get("current_streak", 0),
            }
        return report

    async def suggest_habits(self, goals: str = "", mood: str = "neutral") -> dict[str, Any]:
        """LLM suggest habits based on goals and mood."""
        prompt = (
            f"Suggest 3-5 daily habits for someone whose goals are: '{goals or 'general self-improvement'}' "
            f"and current mood is: {mood}. "
            "Return ONLY a JSON array of objects with 'name' and 'description' keys. No explanation."
        )
        raw = await self._llm_generate(prompt)
        if raw:
            try:
                cleaned = raw.strip()
                if cleaned.startswith("```"):
                    cleaned = cleaned.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
                items = json.loads(cleaned)
                if isinstance(items, list):
                    return {"suggestions": items[:5]}
            except (json.JSONDecodeError, TypeError):
                pass
        defaults = [
            {"name": "Drink 8 glasses of water", "description": "Stay hydrated daily"},
            {"name": "Exercise 30 minutes", "description": "Physical activity for health"},
            {"name": "Read 20 pages", "description": "Daily reading habit"},
            {"name": "Journal for 5 minutes", "description": "Reflect on the day"},
        ]
        return {"suggestions": defaults}

    def toggle_reminder(self, habit_id: str, enabled: bool) -> dict[str, Any]:
        """Enable or disable reminders for a habit."""
        habit = self._get_habit(habit_id)
        if not habit:
            return {"error": f"Habit {habit_id} not found"}
        habit["reminders_enabled"] = enabled
        self._save()
        return {"habit_id": habit_id, "reminders_enabled": enabled}


habit_builder = HabitBuilder()
