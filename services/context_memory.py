"""
Context Memory — Conversation History with Topic Extraction and Correction Learning
"""

import json
import re
from pathlib import Path
from datetime import datetime, timedelta
from typing import Any, Optional
from dataclasses import dataclass, field, asdict


@dataclass
class ConversationTurn:
    timestamp: str
    user_msg: str
    agent_reply: str
    tools_used: list[str] = field(default_factory=list)
    corrections: list[dict[str, str]] = field(default_factory=list)
    topics: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class ContextMemory:
    """Stores conversations, extracts topics, and learns from corrections."""

    def __init__(self) -> None:
        self._data_path: Path = Path(__file__).parent.parent / "data" / "context_memory.json"
        self._turns: list[dict[str, Any]] = []
        self._corrections: list[dict[str, Any]] = []
        self._preferences: dict[str, Any] = {}
        self._load()

    def _load(self) -> None:
        try:
            if self._data_path.exists():
                with open(self._data_path) as f:
                    data = json.load(f)
                    self._turns = data.get("turns", [])
                    self._corrections = data.get("corrections", [])
                    self._preferences = data.get("preferences", {})
        except Exception:
            pass

    def _save(self) -> None:
        try:
            self._data_path.parent.mkdir(exist_ok=True)
            with open(self._data_path, "w") as f:
                json.dump(
                    {
                        "turns": self._turns,
                        "corrections": self._corrections,
                        "preferences": self._preferences,
                    },
                    f,
                    indent=2,
                )
        except Exception:
            pass

    def _extract_topics(self, text: str) -> list[str]:
        words = re.findall(r"\b[a-zA-Z]{4,}\b", text.lower())
        stopwords = {
            "this", "that", "with", "from", "have", "been", "were", "they",
            "their", "what", "when", "where", "which", "about", "would",
            "could", "should", "there", "than", "them", "some", "just",
            "also", "more", "very", "your", "into", "will", "does", "each",
        }
        freq: dict[str, int] = {}
        for w in words:
            if w not in stopwords:
                freq[w] = freq.get(w, 0) + 1
        top = sorted(freq.items(), key=lambda x: x[1], reverse=True)[:5]
        return [w for w, _ in top]

    async def _llm_topics(self, text: str) -> Optional[list[str]]:
        try:
            import httpx
            async with httpx.AsyncClient(timeout=15.0) as client:
                res = await client.post(
                    "http://localhost:8000/v1/chat/completions",
                    json={
                        "model": "groq",
                        "messages": [
                            {
                                "role": "user",
                                "content": (
                                    f"Extract 2-5 topic keywords from this text. "
                                    f"Return ONLY a JSON array of lowercase strings. No explanation.\n\n{text[:500]}"
                                ),
                            }
                        ],
                        "temperature": 0.3,
                    },
                )
            if res.status_code == 200:
                raw = res.json()["choices"][0]["message"]["content"].strip()
                if raw.startswith("```"):
                    raw = raw.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
                topics = json.loads(raw)
                if isinstance(topics, list):
                    return [str(t).lower().strip() for t in topics[:5]]
        except Exception:
            pass
        return None

    async def store_turn(
        self,
        user_msg: str,
        agent_reply: str,
        tools_used: Optional[list[str]] = None,
    ) -> dict[str, Any]:
        topics = await self._llm_topics(user_msg) or self._extract_topics(user_msg)
        turn: dict[str, Any] = {
            "timestamp": datetime.now().isoformat(),
            "user_msg": user_msg,
            "agent_reply": agent_reply,
            "tools_used": tools_used or [],
            "corrections": [],
            "topics": topics,
        }
        self._turns.append(turn)
        self._save()
        return turn

    async def get_recent_context(self, n: int = 10) -> list[dict[str, Any]]:
        return self._turns[-n:]

    async def search_context(self, query: str, n: int = 5) -> list[dict[str, Any]]:
        query_lower = query.lower()
        query_words = set(query_lower.split())
        scored: list[tuple[int, dict[str, Any]]] = []
        for turn in self._turns:
            text = f"{turn['user_msg']} {turn['agent_reply']}".lower()
            topic_match = sum(1 for t in turn.get("topics", []) if t in query_lower)
            word_match = sum(1 for w in query_words if w in text)
            score = topic_match * 3 + word_match
            if score > 0:
                scored.append((score, turn))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [t for _, t in scored[:n]]

    async def store_correction(
        self,
        original_reply: str,
        corrected_reply: str,
        reason: str = "",
    ) -> dict[str, Any]:
        correction: dict[str, Any] = {
            "timestamp": datetime.now().isoformat(),
            "original": original_reply,
            "corrected": corrected_reply,
            "reason": reason,
        }
        self._corrections.append(correction)
        if reason:
            key = reason[:50].lower().replace(" ", "_")
            self._preferences[f"correction_{key}"] = corrected_reply[:200]
        self._save()
        return correction

    async def get_corrections(self, n: int = 20) -> list[dict[str, Any]]:
        return self._corrections[-n:]

    async def get_user_preferences(self) -> dict[str, Any]:
        return dict(self._preferences)

    async def get_context_summary(self) -> str:
        recent = self._turns[-20:]
        if not recent:
            return "No conversation history yet."
        topics_all: list[str] = []
        for t in recent:
            topics_all.extend(t.get("topics", []))
        unique_topics = list(dict.fromkeys(topics_all))[:10]
        summary_parts = [
            f"Conversations: {len(self._turns)} total, {len(recent)} recent.",
            f"Topics: {', '.join(unique_topics) if unique_topics else 'N/A'}.",
            f"Corrections learned: {len(self._corrections)}.",
        ]
        if recent:
            summary_parts.append(f"Last topic: {recent[-1].get('topics', ['N/A'])}")
        return " ".join(summary_parts)

    async def get_topics_timeline(self) -> list[dict[str, Any]]:
        daily: dict[str, list[str]] = {}
        for t in self._turns:
            day = t["timestamp"][:10]
            daily.setdefault(day, []).extend(t.get("topics", []))
        timeline: list[dict[str, Any]] = []
        for day in sorted(daily.keys(), reverse=True)[:30]:
            topics = list(dict.fromkeys(daily[day]))
            timeline.append({"date": day, "topics": topics[:8]})
        return timeline


context_memory = ContextMemory()
