"""
Goal Tracking Engine — Intelligent Goal Management with LLM-powered Milestones
"""

import json
import uuid
from pathlib import Path
from datetime import datetime
from typing import Any, Optional
from dataclasses import dataclass, field, asdict



@dataclass
class Milestone:
    title: str
    done: bool = False
    completed_at: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return {"title": self.title, "done": self.done, "completed_at": self.completed_at}


@dataclass
class Goal:
    id: str
    title: str
    description: str = ""
    deadline: str = ""
    milestones: list[dict[str, Any]] = field(default_factory=list)
    progress: int = 0
    status: str = "active"
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    notes: list[dict[str, str]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class GoalEngine:
    """Goal tracking with LLM-generated milestones and smart daily focus."""

    def __init__(self) -> None:
        self._data_path: Path = Path(__file__).parent.parent / "data" / "goals.json"
        self._goals: list[dict[str, Any]] = []
        self._load()

    def _load(self) -> None:
        try:
            if self._data_path.exists():
                with open(self._data_path) as f:
                    self._goals = json.load(f).get("goals", [])
        except Exception:
            self._goals = []

    def _save(self) -> None:
        try:
            self._data_path.parent.mkdir(exist_ok=True)
            with open(self._data_path, "w") as f:
                json.dump({"goals": self._goals}, f, indent=2)
        except Exception:
            pass

    def _get_goal(self, goal_id: str) -> Optional[dict[str, Any]]:
        for g in self._goals:
            if g["id"] == goal_id:
                return g
        return None

    async def _llm_generate(self, prompt: str) -> Optional[str]:
        try:
            import httpx
            async with httpx.AsyncClient(timeout=30.0) as client:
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

    async def _generate_milestones(self, title: str, description: str) -> list[dict[str, str]]:
        prompt = (
            f"Generate 3-5 concise milestones for the goal: '{title}'. "
            f"Description: {description or 'N/A'}. "
            "Return ONLY a JSON array of strings, e.g. [\"Step 1\", \"Step 2\"]. No explanation."
        )
        raw = await self._llm_generate(prompt)
        if raw:
            try:
                cleaned = raw.strip()
                if cleaned.startswith("```"):
                    cleaned = cleaned.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
                items = json.loads(cleaned)
                if isinstance(items, list):
                    return [{"title": str(m), "done": False, "completed_at": None} for m in items[:5]]
            except (json.JSONDecodeError, TypeError):
                pass
        return [
            {"title": "Research and plan", "done": False, "completed_at": None},
            {"title": "Start implementation", "done": False, "completed_at": None},
            {"title": "Review and refine", "done": False, "completed_at": None},
        ]

    async def add_goal(
        self,
        title: str,
        description: str = "",
        deadline: str = "",
        milestones: Optional[list[str]] = None,
    ) -> dict[str, Any]:
        goal_id = uuid.uuid4().hex[:8]
        if milestones:
            ms = [{"title": m, "done": False, "completed_at": None} for m in milestones]
        else:
            ms = await self._generate_milestones(title, description)

        goal: dict[str, Any] = {
            "id": goal_id,
            "title": title,
            "description": description,
            "deadline": deadline,
            "milestones": ms,
            "progress": 0,
            "status": "active",
            "created_at": datetime.now().isoformat(),
            "notes": [],
        }
        self._goals.append(goal)
        self._save()
        return goal

    # ── Phase 4: the AI may PROPOSE goals, never adopt them ──────────────
    # A proposed goal sits in status "proposed" until the human approves it.
    # Rate-limited (2/day) so the AI can't spam proposals; approval is always
    # a human action via the API/UI. This is a rate limit, not a behavior rule.
    MAX_PROPOSALS_PER_DAY = 2

    async def propose_goal(
        self,
        title: str,
        description: str = "",
        rationale: str = "",
    ) -> dict[str, Any] | None:
        """AI-proposed goal. Returns None if the daily proposal budget is spent."""
        today = datetime.now().strftime("%Y-%m-%d")
        todays = [
            g for g in self._goals
            if g.get("status") == "proposed" and str(g.get("created_at", "")).startswith(today)
        ]
        if len(todays) >= self.MAX_PROPOSALS_PER_DAY:
            return None
        goal: dict[str, Any] = {
            "id": uuid.uuid4().hex[:8],
            "title": title,
            "description": description,
            "rationale": rationale,
            "deadline": "",
            "milestones": [],
            "progress": 0,
            "status": "proposed",
            "created_at": datetime.now().isoformat(),
            "notes": [],
        }
        self._goals.append(goal)
        self._save()
        return goal

    async def approve_goal(self, goal_id: str) -> dict[str, Any] | None:
        """Human approves a proposed goal → it becomes active."""
        goal = self._get_goal(goal_id)
        if not goal or goal.get("status") != "proposed":
            return None
        goal["status"] = "active"
        self._save()
        return goal

    async def reject_goal(self, goal_id: str) -> bool:
        """Human rejects a proposed goal."""
        goal = self._get_goal(goal_id)
        if not goal or goal.get("status") != "proposed":
            return False
        goal["status"] = "rejected"
        self._save()
        return True

    async def update_progress(self, goal_id: str, progress: int, note: str = "") -> dict[str, Any] | None:
        goal = self._get_goal(goal_id)
        if not goal:
            return None
        goal["progress"] = max(0, min(100, progress))
        if note:
            goal["notes"].append({"note": note, "at": datetime.now().isoformat()})
        if goal["progress"] >= 100:
            goal["status"] = "completed"
            for ms in goal["milestones"]:
                if not ms["done"]:
                    ms["done"] = True
                    ms["completed_at"] = datetime.now().isoformat()
        self._save()
        return goal

    async def complete_milestone(self, goal_id: str, milestone_index: int) -> dict[str, Any] | None:
        goal = self._get_goal(goal_id)
        if not goal or milestone_index < 0 or milestone_index >= len(goal["milestones"]):
            return None
        goal["milestones"][milestone_index]["done"] = True
        goal["milestones"][milestone_index]["completed_at"] = datetime.now().isoformat()
        done_count = sum(1 for m in goal["milestones"] if m["done"])
        total = len(goal["milestones"])
        goal["progress"] = int((done_count / total) * 100) if total else 0
        if goal["progress"] >= 100:
            goal["status"] = "completed"
        self._save()
        return goal

    async def list_goals(self, status_filter: Optional[str] = None) -> list[dict[str, Any]]:
        goals = self._goals
        if status_filter:
            goals = [g for g in goals if g["status"] == status_filter]
        return goals

    async def get_goal(self, goal_id: str) -> Optional[dict[str, Any]]:
        return self._get_goal(goal_id)

    async def delete_goal(self, goal_id: str) -> bool:
        goal = self._get_goal(goal_id)
        if not goal:
            return False
        self._goals.remove(goal)
        self._save()
        return True

    async def get_daily_focus(self) -> dict[str, Any]:
        now = datetime.now()
        active = [g for g in self._goals if g["status"] == "active"]
        if not active:
            return {"focus": "No active goals. Create one to get started!", "goals": []}
        scored: list[tuple[float, dict[str, Any]]] = []
        for g in active:
            urgency = 0.0
            if g.get("deadline"):
                try:
                    dl = datetime.fromisoformat(g["deadline"])
                    days_left = (dl - now).total_seconds() / 86400
                    urgency = max(0, 1.0 - days_left / 14)
                except ValueError:
                    pass
            progress_score = g["progress"] / 100.0
            score = urgency * 0.7 + (1.0 - progress_score) * 0.3
            scored.append((score, g))
        scored.sort(key=lambda x: x[0], reverse=True)
        top = [g for _, g in scored[:3]]
        return {
            "focus": f"Focus on: {top[0]['title']}" if top else "Relax!",
            "goals": top,
        }

    async def get_progress_report(self, goal_id: Optional[str] = None) -> dict[str, Any]:
        if goal_id:
            g = self._get_goal(goal_id)
            if not g:
                return {"error": "Goal not found"}
            return {
                "goal": g["title"],
                "progress": g["progress"],
                "status": g["status"],
                "milestones_done": sum(1 for m in g["milestones"] if m["done"]),
                "milestones_total": len(g["milestones"]),
                "deadline": g.get("deadline", "None"),
            }
        active = [g for g in self._goals if g["status"] == "active"]
        completed = [g for g in self._goals if g["status"] == "completed"]
        avg_progress = sum(g["progress"] for g in active) / len(active) if active else 0
        return {
            "total_goals": len(self._goals),
            "active": len(active),
            "completed": len(completed),
            "average_progress": round(avg_progress, 1),
            "goals": [{"title": g["title"], "progress": g["progress"], "status": g["status"]} for g in self._goals],
        }


goal_engine = GoalEngine()
