"""
Pattern Engine — Habit Detection, Mood Tracking, and Schedule Adaptation
"""

import json
import uuid
from pathlib import Path
from datetime import datetime, timedelta
from typing import Any, Optional
from collections import Counter


class PatternEngine:
    """Detects behavioral patterns, tracks mood, and suggests optimal schedules."""

    def __init__(self) -> None:
        self._data_path: Path = Path(__file__).parent.parent / "data" / "patterns.json"
        self._activities: list[dict[str, Any]] = []
        self._moods: list[dict[str, Any]] = []
        self._patterns: list[dict[str, Any]] = []
        self._streaks: dict[str, dict[str, Any]] = {}
        self._load()

    def _load(self) -> None:
        try:
            if self._data_path.exists():
                with open(self._data_path) as f:
                    data = json.load(f)
                    self._activities = data.get("activities", [])
                    self._moods = data.get("moods", [])
                    self._patterns = data.get("patterns", [])
                    self._streaks = data.get("streaks", {})
        except Exception:
            pass

    def _save(self) -> None:
        try:
            self._data_path.parent.mkdir(exist_ok=True)
            with open(self._data_path, "w") as f:
                json.dump(
                    {
                        "activities": self._activities[-500:],
                        "moods": self._moods[-500:],
                        "patterns": self._patterns,
                        "streaks": self._streaks,
                    },
                    f,
                    indent=2,
                )
        except Exception:
            pass

    async def record_activity(self, activity: str, metadata: Optional[dict[str, Any]] = None) -> dict[str, Any]:
        entry: dict[str, Any] = {
            "id": uuid.uuid4().hex[:8],
            "activity": activity,
            "timestamp": datetime.now().isoformat(),
            "hour": datetime.now().hour,
            "day": datetime.now().strftime("%A"),
            "metadata": metadata or {},
        }
        self._activities.append(entry)
        self._update_streak(activity)
        self._save()
        return entry

    async def record_mood(self, mood: str, intensity: int = 5) -> dict[str, Any]:
        entry: dict[str, Any] = {
            "id": uuid.uuid4().hex[:8],
            "mood": mood.lower().strip(),
            "intensity": max(1, min(10, intensity)),
            "timestamp": datetime.now().isoformat(),
            "hour": datetime.now().hour,
            "day": datetime.now().strftime("%A"),
        }
        self._moods.append(entry)
        self._save()
        return entry

    async def detect_patterns(self, days: int = 30) -> list[dict[str, Any]]:
        cutoff = (datetime.now() - timedelta(days=days)).isoformat()
        recent = [a for a in self._activities if a["timestamp"] >= cutoff]
        if len(recent) < 5:
            return self._patterns

        hour_counts = Counter(a["hour"] for a in recent)
        day_counts = Counter(a["day"] for a in recent)
        activity_counts = Counter(a["activity"] for a in recent)

        new_patterns: list[dict[str, Any]] = []
        for activity, count in activity_counts.most_common(10):
            times = [a["hour"] for a in recent if a["activity"] == activity]
            peak_hour = Counter(times).most_common(1)
            days_done = [a["day"] for a in recent if a["activity"] == activity]
            peak_day = Counter(days_done).most_common(1)

            pattern: dict[str, Any] = {
                "id": uuid.uuid4().hex[:8],
                "pattern_type": "activity",
                "description": f"'{activity}' done {count}x in {days}d",
                "frequency": count,
                "confidence": min(1.0, count / (days * 0.5)),
                "data": {
                    "activity": activity,
                    "peak_hour": peak_hour[0][0] if peak_hour else None,
                    "peak_day": peak_day[0][0] if peak_day else None,
                    "total_count": count,
                },
            }
            new_patterns.append(pattern)

        if hour_counts:
            peak_hours = hour_counts.most_common(3)
            new_patterns.append({
                "id": uuid.uuid4().hex[:8],
                "pattern_type": "time",
                "description": f"Most active at hours: {[h for h, _ in peak_hours]}",
                "frequency": sum(c for _, c in peak_hours),
                "confidence": 0.7,
                "data": {"peak_hours": dict(peak_hours)},
            })

        self._patterns = new_patterns
        self._save()
        return self._patterns

    async def get_active_patterns(self) -> list[dict[str, Any]]:
        return [p for p in self._patterns if p.get("confidence", 0) >= 0.3]

    async def get_schedule_suggestion(self) -> dict[str, Any]:
        if not self._patterns:
            return {"suggestion": "Need more data. Keep recording activities!", "schedule": []}
        schedule: list[dict[str, Any]] = []
        time_patterns = [p for p in self._patterns if p["pattern_type"] == "time"]
        activity_patterns = [p for p in self._patterns if p["pattern_type"] == "activity"]
        if time_patterns:
            peak = time_patterns[0].get("data", {}).get("peak_hours", {})
            for hour, count in sorted(peak.items(), key=lambda x: x[1], reverse=True):
                related = [
                    p["data"]["activity"]
                    for p in activity_patterns
                    if p["data"].get("peak_hour") == int(hour)
                ]
                schedule.append({
                    "hour": int(hour),
                    "suggested_activity": related[0] if related else "Focus work",
                    "confidence": count,
                })
        if not schedule:
            schedule = [
                {"hour": 9, "suggested_activity": "Deep work", "confidence": 0.5},
                {"hour": 14, "suggested_activity": "Light tasks", "confidence": 0.5},
                {"hour": 20, "suggested_activity": "Review/plan", "confidence": 0.5},
            ]
        return {"suggestion": "Based on your patterns", "schedule": schedule}

    async def get_mood_trend(self, days: int = 7) -> dict[str, Any]:
        cutoff = (datetime.now() - timedelta(days=days)).isoformat()
        recent = [m for m in self._moods if m["timestamp"] >= cutoff]
        if not recent:
            return {"trend": "no_data", "moods": [], "average_intensity": 0}
        mood_counts = Counter(m["mood"] for m in recent)
        avg_intensity = sum(m["intensity"] for m in recent) / len(recent)
        daily_moods: dict[str, list[int]] = {}
        for m in recent:
            day = m["timestamp"][:10]
            daily_moods.setdefault(day, []).append(m["intensity"])
        trend = "stable"
        if len(daily_moods) >= 2:
            days_list = sorted(daily_moods.keys())
            early = sum(daily_moods[days_list[0]]) / len(daily_moods[days_list[0]])
            late = sum(daily_moods[days_list[-1]]) / len(daily_moods[days_list[-1]])
            if late > early + 1:
                trend = "improving"
            elif late < early - 1:
                trend = "declining"
        return {
            "trend": trend,
            "most_common": mood_counts.most_common(3),
            "average_intensity": round(avg_intensity, 1),
            "total_entries": len(recent),
        }

    async def get_habit_streak(self, habit_name: str) -> dict[str, Any]:
        streak = self._streaks.get(habit_name, {"current": 0, "best": 0, "last_date": None})
        return {
            "habit": habit_name,
            "current_streak": streak["current"],
            "best_streak": streak["best"],
            "last_done": streak["last_date"],
        }

    async def update_pattern(self, pattern_id: str, data: dict[str, Any]) -> Optional[dict[str, Any]]:
        for p in self._patterns:
            if p["id"] == pattern_id:
                p["data"].update(data)
                self._save()
                return p
        return None

    def _update_streak(self, activity: str) -> None:
        today = datetime.now().strftime("%Y-%m-%d")
        streak = self._streaks.get(activity, {"current": 0, "best": 0, "last_date": None})
        last = streak.get("last_date")
        if last == today:
            return
        if last:
            last_dt = datetime.strptime(last, "%Y-%m-%d")
            diff = (datetime.now() - last_dt).days
            if diff == 1:
                streak["current"] += 1
            elif diff > 1:
                streak["current"] = 1
        else:
            streak["current"] = 1
        streak["best"] = max(streak["best"], streak["current"])
        streak["last_date"] = today
        self._streaks[activity] = streak


pattern_engine = PatternEngine()
