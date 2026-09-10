"""
Preference Engine — User Preference Learning + Adaptation
=========================================================
Learn and adapt to user preferences: response style, language, active hours,
topic interests. Observes behavior and accepts explicit overrides.

Persistence: data/preferences.json
"""

import json
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional
from dataclasses import dataclass, field, asdict
from datetime import datetime


@dataclass
class UserPreference:
    category: str  # response_style/language/time/personal
    key: str
    value: Any
    confidence: float = 0.5  # 0-1
    source: str = "observed"  # observed/explicit
    last_updated: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class PreferenceEngine:
    """User preference learning and adaptation engine."""

    def __init__(self, store_path: Optional[Path] = None):
        self._store_path = store_path or Path(__file__).parent.parent / "data" / "preferences.json"
        self._preferences: Dict[str, Dict[str, Any]] = {}  # key: "category.key"
        self._load()

    # ── Persistence ─────────────────────────────────────────────────────────

    def _load(self) -> None:
        try:
            if self._store_path.exists():
                data = json.loads(self._store_path.read_text())
                self._preferences = data.get("preferences", {})
        except Exception as e:
            print(f"[PreferenceEngine] load note: {e}")
            self._preferences = {}

    def _save(self) -> None:
        try:
            self._store_path.parent.mkdir(exist_ok=True)
            tmp = self._store_path.with_suffix(".tmp")
            tmp.write_text(json.dumps({"preferences": self._preferences}, indent=2, ensure_ascii=False))
            tmp.replace(self._store_path)
        except Exception as e:
            print(f"[PreferenceEngine] save note: {e}")

    def _pref_key(self, category: str, key: str) -> str:
        return f"{category}.{key}"

    # ── Core API ────────────────────────────────────────────────────────────

    def set_preference(
        self,
        category: str,
        key: str,
        value: Any,
        source: str = "explicit",
        confidence: float = 0.9,
    ) -> Dict[str, Any]:
        """Manually set a preference."""
        pk = self._pref_key(category, key)
        pref = UserPreference(
            category=category,
            key=key,
            value=value,
            confidence=confidence,
            source=source,
        ).to_dict()

        self._preferences[pk] = pref
        self._save()
        return {"success": True, "preference": pref}

    def observe_preference(
        self,
        category: str,
        key: str,
        value: Any,
        confidence: float = 0.5,
    ) -> Dict[str, Any]:
        """Observe a preference from behavior (lower confidence than explicit)."""
        pk = self._pref_key(category, key)
        existing = self._preferences.get(pk)

        if existing:
            # Update confidence: explicit preferences resist change
            old_source = existing.get("source", "observed")
            old_conf = existing.get("confidence", 0.5)

            if old_source == "explicit" and old_conf > 0.7:
                return {"success": False, "message": "Explicit preference not overridden by observation"}

            # If same value, boost confidence. If different, check confidence.
            if existing.get("value") == value:
                new_conf = min(0.95, old_conf + 0.1)
                existing["confidence"] = new_conf
                existing["last_updated"] = datetime.now().isoformat()
                self._save()
                return {"success": True, "preference": existing, "action": "confidence_boosted"}

            # Different value: only override if observation confidence is high enough
            if confidence > old_conf:
                existing["value"] = value
                existing["confidence"] = min(0.8, confidence)
                existing["last_updated"] = datetime.now().isoformat()
                self._save()
                return {"success": True, "preference": existing, "action": "updated"}
            return {"success": False, "message": "Observation confidence too low to override"}
        else:
            # New observed preference
            pref = UserPreference(
                category=category,
                key=key,
                value=value,
                confidence=confidence,
                source="observed",
            ).to_dict()
            self._preferences[pk] = pref
            self._save()
            return {"success": True, "preference": pref, "action": "created"}

    def get_preference(self, category: Optional[str] = None, key: Optional[str] = None) -> Any:
        """Get preference(s). If category+key, returns value. If just category, returns dict."""
        if category and key:
            pk = self._pref_key(category, key)
            pref = self._preferences.get(pk)
            return pref.get("value") if pref else None

        if category:
            result = {}
            for pk, pref in self._preferences.items():
                if pref.get("category") == category:
                    result[pref["key"]] = pref.get("value")
            return result

        # Return all preferences grouped by category
        grouped: Dict[str, Dict[str, Any]] = {}
        for pref in self._preferences.values():
            cat = pref.get("category", "other")
            if cat not in grouped:
                grouped[cat] = {}
            grouped[cat][pref["key"]] = pref.get("value")
        return grouped

    def get_all_preferences(self) -> Dict[str, Any]:
        """Full preference map."""
        return {
            "preferences": list(self._preferences.values()),
            "total": len(self._preferences),
            "categories": list(set(p.get("category", "") for p in self._preferences.values())),
        }

    def get_response_style(self) -> Dict[str, Any]:
        """Get how user likes responses: formality, length, language."""
        return {
            "formality": self.get_preference("response_style", "formality") or "casual",
            "length": self.get_preference("response_style", "length") or "medium",
            "language": self.get_preference("language", "primary") or "en",
            "secondary_language": self.get_preference("language", "secondary") or "ur",
            "emoji_usage": self.get_preference("response_style", "emoji") or "minimal",
            "technical_depth": self.get_preference("response_style", "technical_depth") or "medium",
        }

    def get_active_hours(self) -> Dict[str, Any]:
        """When user is most active."""
        return {
            "peak_start": self.get_preference("time", "peak_start") or "09:00",
            "peak_end": self.get_preference("time", "peak_end") or "22:00",
            "timezone": self.get_preference("time", "timezone") or "Asia/Karachi",
            "wake_time": self.get_preference("time", "wake_time") or "07:00",
            "sleep_time": self.get_preference("time", "sleep_time") or "23:00",
        }

    def get_topic_interests(self) -> List[str]:
        """What topics the user cares about."""
        interests = self.get_preference("personal", "topics")
        if isinstance(interests, list):
            return interests
        # Build from observed preferences
        topics = []
        for pk, pref in self._preferences.items():
            if pref.get("category") == "personal" and pref.get("key") == "topic":
                topics.append(pref.get("value", ""))
        return topics if topics else ["technology", "ai", "productivity"]

    async def analyze_conversations(self, turns: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Extract preferences from conversation history."""
        if not turns:
            return {"preferences_found": 0}

        extracted = []

        # Detect language preference
        urdu_count = 0
        english_count = 0
        for turn in turns:
            text = turn.get("text", turn.get("content", ""))
            if any(c in text for c in "آبپتثجچحخدذرزژسشصضطظعغفقکگلمنوهی"):
                urdu_count += 1
            elif text.strip():
                english_count += 1

        if urdu_count > english_count * 0.3:
            result = self.observe_preference("language", "secondary", "ur", confidence=0.7)
            if result.get("success"):
                extracted.append("language.secondary=ur")

        # Detect formality from greeting/response patterns
        formal_signals = ["sir", "ma'am", "please", "kindly", "respectfully"]
        casual_signals = ["hey", "yo", "dude", "cool", "lol", "haha", "acha", "theek"]
        formal_count = 0
        casual_count = 0
        for turn in turns:
            text = turn.get("text", turn.get("content", "")).lower()
            formal_count += sum(1 for s in formal_signals if s in text)
            casual_count += sum(1 for s in casual_signals if s in text)

        if formal_count > casual_count * 2:
            result = self.observe_preference("response_style", "formality", "formal", confidence=0.6)
            if result.get("success"):
                extracted.append("response_style.formality=formal")
        elif casual_count > formal_count:
            result = self.observe_preference("response_style", "formality", "casual", confidence=0.6)
            if result.get("success"):
                extracted.append("response_style.formality=casual")

        # Detect response length preference from user's message lengths
        avg_len = sum(len(t.get("text", t.get("content", ""))) for t in turns) / max(len(turns), 1)
        if avg_len < 20:
            result = self.observe_preference("response_style", "length", "concise", confidence=0.5)
            if result.get("success"):
                extracted.append("response_style.length=concise")
        elif avg_len > 80:
            result = self.observe_preference("response_style", "length", "detailed", confidence=0.5)
            if result.get("success"):
                extracted.append("response_style.length=detailed")

        # Detect emoji usage
        emoji_count = sum(
            1 for turn in turns
            for c in turn.get("text", turn.get("content", ""))
            if ord(c) > 127000
        )
        if emoji_count > 5:
            result = self.observe_preference("response_style", "emoji", "frequent", confidence=0.5)
            if result.get("success"):
                extracted.append("response_style.emoji=frequent")

        # Detect active hours from timestamps
        for turn in turns:
            ts = turn.get("timestamp", turn.get("created_at", ""))
            if ts:
                try:
                    if isinstance(ts, (int, float)):
                        dt = datetime.fromtimestamp(ts)
                    else:
                        dt = datetime.fromisoformat(ts)
                    hour = dt.hour
                    if 6 <= hour <= 12:
                        self.observe_preference("time", "active_morning", True, confidence=0.4)
                    elif 18 <= hour <= 23:
                        self.observe_preference("time", "active_evening", True, confidence=0.4)
                except Exception:
                    pass

        # Detect topic interests from keywords
        tech_keywords = ["code", "python", "api", "server", "database", "ai", "ml", "programming", "bug", "deploy"]
        health_keywords = ["exercise", "gym", "walk", "health", "sleep", "diet", "weight"]
        finance_keywords = ["money", "invest", "stock", "budget", "expense", "saving"]
        project_keywords = ["project", "deadline", "task", "meeting", "report", "presentation"]

        all_text = " ".join(t.get("text", t.get("content", "")) for t in turns).lower()
        topic_scores = {
            "technology": sum(1 for k in tech_keywords if k in all_text),
            "health": sum(1 for k in health_keywords if k in all_text),
            "finance": sum(1 for k in finance_keywords if k in all_text),
            "productivity": sum(1 for k in project_keywords if k in all_text),
        }
        top_topics = [t for t, s in sorted(topic_scores.items(), key=lambda x: x[1], reverse=True) if s > 0]
        if top_topics:
            result = self.observe_preference("personal", "topics", top_topics, confidence=0.6)
            if result.get("success"):
                extracted.append(f"personal.topics={top_topics}")

        self._save()
        return {"preferences_found": len(extracted), "extracted": extracted}

    def export_preferences(self) -> Dict[str, Any]:
        """Export all preferences."""
        return {
            "preferences": list(self._preferences.values()),
            "exported_at": datetime.now().isoformat(),
        }

    def import_preferences(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Import preferences from JSON."""
        imported = 0
        skipped = 0
        prefs = data.get("preferences", []) if isinstance(data, dict) else []

        for pref in prefs:
            cat = pref.get("category", "")
            key = pref.get("key", "")
            pk = self._pref_key(cat, key)

            if pk in self._preferences:
                existing = self._preferences[pk]
                # Only override if import has higher confidence
                if pref.get("confidence", 0) > existing.get("confidence", 0):
                    self._preferences[pk] = {
                        "category": cat,
                        "key": key,
                        "value": pref.get("value"),
                        "confidence": pref.get("confidence", 0.5),
                        "source": pref.get("source", "imported"),
                        "last_updated": datetime.now().isoformat(),
                    }
                    imported += 1
                else:
                    skipped += 1
            else:
                self._preferences[pk] = {
                    "category": cat,
                    "key": key,
                    "value": pref.get("value"),
                    "confidence": pref.get("confidence", 0.5),
                    "source": pref.get("source", "imported"),
                    "last_updated": datetime.now().isoformat(),
                }
                imported += 1

        self._save()
        return {"success": True, "imported": imported, "skipped": skipped}


# Global singleton
preference_engine = PreferenceEngine()
