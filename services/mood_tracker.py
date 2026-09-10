"""
Mood Tracker Service — Voice tone + text sentiment mood tracking with trend analysis
"""

import json
import asyncio
from pathlib import Path
from datetime import datetime, timedelta
from typing import Any, Optional
from dataclasses import dataclass, field, asdict
from collections import Counter

from services.config import config

VALID_MOODS = ["happy", "sad", "angry", "anxious", "neutral", "excited", "tired"]


@dataclass
class MoodEntry:
    id: str
    mood: str
    intensity: int  # 1-10
    source: str  # voice, text, manual
    context: str = ""
    triggers: list[str] = field(default_factory=list)
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class MoodTracker:
    """Mood tracking with LLM sentiment analysis and trend detection."""

    def __init__(self) -> None:
        self._data_path: Path = Path(__file__).parent.parent / "data" / "moods.json"
        self._entries: list[dict[str, Any]] = []
        self._load()

    def _load(self) -> None:
        try:
            if self._data_path.exists():
                with open(self._data_path) as f:
                    self._entries = json.load(f).get("entries", [])
        except Exception:
            self._entries = []

    def _save(self) -> None:
        try:
            self._data_path.parent.mkdir(exist_ok=True)
            with open(self._data_path, "w") as f:
                json.dump({"entries": self._entries}, f, indent=2)
        except Exception:
            pass

    def _gen_id(self) -> str:
        import uuid
        return uuid.uuid4().hex[:8]

    async def _llm_analyze(self, prompt: str) -> Optional[str]:
        try:
            import httpx
            async with httpx.AsyncClient(timeout=15.0) as client:
                res = await client.post(
                    "http://localhost:8000/v1/chat/completions",
                    json={
                        "model": "groq",
                        "messages": [{"role": "user", "content": prompt}],
                        "temperature": 0.3,
                    },
                )
            if res.status_code == 200:
                return res.json()["choices"][0]["message"]["content"].strip()
        except Exception:
            pass
        return None

    def record_mood(
        self,
        mood: str,
        intensity: int = 5,
        source: str = "manual",
        context: str = "",
        triggers: Optional[list[str]] = None,
    ) -> dict[str, Any]:
        """Log a mood entry."""
        mood = mood.lower().strip()
        if mood not in VALID_MOODS:
            mood = "neutral"
        intensity = max(1, min(10, intensity))
        entry = {
            "id": self._gen_id(),
            "mood": mood,
            "intensity": intensity,
            "source": source,
            "context": context,
            "triggers": triggers or [],
            "timestamp": datetime.now().isoformat(),
        }
        self._entries.append(entry)
        self._save()
        return entry

    async def analyze_text_mood(self, text: str) -> dict[str, Any]:
        """Use LLM to analyze mood from text."""
        prompt = (
            f'Analyze the mood of this text and respond with ONLY JSON: {{"mood": "<one of {VALID_MOODS}>", '
            f'"intensity": <1-10>, "triggers": ["<trigger>"]}}. Text: "{text[:500]}"'
        )
        raw = await self._llm_analyze(prompt)
        if raw:
            try:
                cleaned = raw.strip()
                if cleaned.startswith("```"):
                    cleaned = cleaned.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
                parsed = json.loads(cleaned)
                mood = parsed.get("mood", "neutral")
                if mood not in VALID_MOODS:
                    mood = "neutral"
                intensity = max(1, min(10, int(parsed.get("intensity", 5))))
                triggers = parsed.get("triggers", [])
                return {"mood": mood, "intensity": intensity, "triggers": triggers}
            except (json.JSONDecodeError, TypeError, ValueError):
                pass
        return {"mood": "neutral", "intensity": 5, "triggers": []}

    async def analyze_voice_mood(self, audio_features: dict[str, Any]) -> dict[str, Any]:
        """Mood detection from voice audio features (pitch, speed, volume)."""
        pitch = audio_features.get("pitch", 0)
        speed = audio_features.get("speed", 0)
        volume = audio_features.get("volume", 0)
        if pitch > 200 and speed > 1.2:
            mood, intensity = "excited", 8
        elif pitch < 120 and speed < 0.8:
            mood, intensity = "tired", 6
        elif volume > 0.7 and speed > 1.3:
            mood, intensity = "angry", 8
        elif pitch < 150 and volume < 0.3:
            mood, intensity = "sad", 7
        else:
            mood, intensity = "neutral", 5
        return {"mood": mood, "intensity": intensity, "triggers": ["voice_analysis"]}

    def get_mood_history(self, days: int = 30) -> list[dict[str, Any]]:
        """Get mood entries from the last N days."""
        cutoff = (datetime.now() - timedelta(days=days)).isoformat()
        return [e for e in self._entries if e.get("timestamp", "") >= cutoff]

    def get_mood_trend(self, days: int = 7) -> dict[str, Any]:
        """Analyze mood trend over N days: improving, declining, or stable."""
        cutoff = (datetime.now() - timedelta(days=days)).isoformat()
        recent = [e for e in self._entries if e.get("timestamp", "") >= cutoff]
        if len(recent) < 3:
            return {"trend": "insufficient_data", "entries": len(recent)}
        half = len(recent) // 2
        first_half = recent[:half]
        second_half = recent[half:]
        avg_first = sum(e.get("intensity", 5) for e in first_half) / len(first_half)
        avg_second = sum(e.get("intensity", 5) for e in second_half) / len(second_half)
        positive_moods = {"happy", "excited"}
        pos_first = sum(1 for e in first_half if e.get("mood") in positive_moods) / len(first_half)
        pos_second = sum(1 for e in second_half if e.get("mood") in positive_moods) / len(second_half)
        score_first = avg_first * 0.5 + pos_first * 10 * 0.5
        score_second = avg_second * 0.5 + pos_second * 10 * 0.5
        diff = score_second - score_first
        if diff > 1:
            trend = "improving"
        elif diff < -1:
            trend = "declining"
        else:
            trend = "stable"
        return {
            "trend": trend,
            "change": round(diff, 2),
            "avg_intensity": round(avg_second, 1),
            "positive_ratio": round(pos_second, 2),
            "entries_analyzed": len(recent),
        }

    def get_mood_at_time(self, hour: Optional[int] = None, day: Optional[str] = None) -> dict[str, Any]:
        """Typical mood at a given hour or day of week."""
        if hour is None:
            hour = datetime.now().hour
        if day is None:
            day = datetime.now().strftime("%A")
        matching: list[dict[str, Any]] = []
        for e in self._entries:
            try:
                ts = datetime.fromisoformat(e["timestamp"])
                if ts.hour == hour:
                    matching.append(e)
            except (ValueError, KeyError):
                continue
        if not matching:
            return {"mood": "no_data", "count": 0, "hour": hour, "day": day}
        mood_counts = Counter(e.get("mood", "neutral") for e in matching)
        most_common = mood_counts.most_common(1)[0][0]
        avg_intensity = sum(e.get("intensity", 5) for e in matching) / len(matching)
        return {
            "typical_mood": most_common,
            "avg_intensity": round(avg_intensity, 1),
            "count": len(matching),
            "hour": hour,
            "day": day,
        }

    def get_mood_summary(self) -> dict[str, Any]:
        """Overall mood summary."""
        if not self._entries:
            return {"total_entries": 0, "message": "No mood data yet"}
        mood_counts = Counter(e.get("mood", "neutral") for e in self._entries)
        avg_intensity = sum(e.get("intensity", 5) for e in self._entries) / len(self._entries)
        return {
            "total_entries": len(self._entries),
            "mood_distribution": dict(mood_counts),
            "most_common": mood_counts.most_common(1)[0][0],
            "average_intensity": round(avg_intensity, 1),
            "first_entry": self._entries[0].get("timestamp"),
            "last_entry": self._entries[-1].get("timestamp"),
        }

    def get_triggers(self) -> list[dict[str, Any]]:
        """Most common mood triggers."""
        trigger_counts: Counter = Counter()
        for e in self._entries:
            for t in e.get("triggers", []):
                trigger_counts[t] += 1
        return [{"trigger": t, "count": c} for t, c in trigger_counts.most_common(10)]

    async def suggest_mood_action(self, current_mood: str) -> dict[str, Any]:
        """LLM suggest an activity based on current mood."""
        prompt = (
            f"Suggest 2-3 short activities for someone feeling {current_mood}. "
            "Return ONLY a JSON array of strings, e.g. [\"Go for a walk\", \"Listen to music\"]. No explanation."
        )
        raw = await self._llm_analyze(prompt)
        if raw:
            try:
                cleaned = raw.strip()
                if cleaned.startswith("```"):
                    cleaned = cleaned.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
                items = json.loads(cleaned)
                if isinstance(items, list):
                    return {"mood": current_mood, "suggestions": [str(s) for s in items[:5]]}
            except (json.JSONDecodeError, TypeError):
                pass
        fallback = {
            "happy": ["Share your joy with someone", "Journal about it"],
            "sad": ["Take a gentle walk", "Call a friend"],
            "angry": ["Deep breathing exercise", "Physical exercise"],
            "anxious": ["Try grounding technique", "Write down worries"],
            "tired": ["Take a nap", "Light stretching"],
            "excited": ["Channel energy into a project", "Document the moment"],
            "neutral": ["Try something new", "Set a small goal"],
        }
        return {"mood": current_mood, "suggestions": fallback.get(current_mood, ["Relax and breathe"])}

    def get_mood_chart_data(self, days: int = 7) -> dict[str, Any]:
        """Chart-ready mood data for the last N days."""
        cutoff = (datetime.now() - timedelta(days=days)).isoformat()
        recent = [e for e in self._entries if e.get("timestamp", "") >= cutoff]
        daily: dict[str, list[int]] = {}
        for e in recent:
            try:
                day_str = datetime.fromisoformat(e["timestamp"]).strftime("%Y-%m-%d")
                daily.setdefault(day_str, []).append(e.get("intensity", 5))
            except (ValueError, KeyError):
                continue
        labels = sorted(daily.keys())
        values = [round(sum(daily[d]) / len(daily[d]), 1) for d in labels]
        mood_counts = Counter(e.get("mood", "neutral") for e in recent)
        return {
            "labels": labels,
            "intensity_by_day": values,
            "mood_distribution": dict(mood_counts),
            "total_entries": len(recent),
        }


mood_tracker = MoodTracker()
