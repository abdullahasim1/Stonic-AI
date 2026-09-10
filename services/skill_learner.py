"""
Skill Learner — Self-improvement Skill Learning Pipeline
=========================================================
Track skills the system learns over time: from user teaching, reflection,
or external sources. Track usage, proficiency, and suggest new skills.

Persistence: data/learned_skills.json
"""

import json
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional
from dataclasses import dataclass, field, asdict
from datetime import datetime


@dataclass
class LearnedSkill:
    id: str
    name: str
    description: str = ""
    source: str = "user_taught"  # user_taught/reflection/internet
    proficiency: int = 50  # 0-100
    examples: List[Dict[str, Any]] = field(default_factory=list)
    last_used: Optional[str] = None
    use_count: int = 0
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class SkillLearner:
    """Self-improvement skill learning pipeline."""

    def __init__(self, store_path: Optional[Path] = None):
        self._store_path = store_path or Path(__file__).parent.parent / "data" / "learned_skills.json"
        self._skills: Dict[str, Dict[str, Any]] = {}
        self._load()

    # ── Persistence ─────────────────────────────────────────────────────────

    def _load(self) -> None:
        try:
            if self._store_path.exists():
                data = json.loads(self._store_path.read_text())
                self._skills = data.get("skills", {})
        except Exception as e:
            print(f"[SkillLearner] load note: {e}")
            self._skills = {}

    def _save(self) -> None:
        try:
            self._store_path.parent.mkdir(exist_ok=True)
            tmp = self._store_path.with_suffix(".tmp")
            tmp.write_text(json.dumps({"skills": self._skills}, indent=2, ensure_ascii=False))
            tmp.replace(self._store_path)
        except Exception as e:
            print(f"[SkillLearner] save note: {e}")

    # ── Core API ────────────────────────────────────────────────────────────

    def learn_skill(
        self,
        name: str,
        description: str = "",
        examples: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """Add a new learned skill."""
        # Check for duplicate name
        for skill in self._skills.values():
            if skill.get("name", "").lower() == name.lower():
                return {"success": False, "error": f"Skill '{name}' already exists (id: {skill['id']})"}

        skill_id = uuid.uuid4().hex[:8]
        skill = LearnedSkill(
            id=skill_id,
            name=name,
            description=description,
            examples=examples or [],
        ).to_dict()

        self._skills[skill_id] = skill
        self._save()
        return {"success": True, "skill": skill}

    def record_use(self, skill_id: str, context: str = "", success: bool = True) -> Dict[str, Any]:
        """Track usage of a skill."""
        skill = self._skills.get(skill_id)
        if not skill:
            return {"success": False, "error": "Skill not found"}

        skill["use_count"] = skill.get("use_count", 0) + 1
        skill["last_used"] = datetime.now().isoformat()

        # Proficiency boost on success, penalty on failure
        if success:
            skill["proficiency"] = min(100, skill.get("proficiency", 50) + 2)
        else:
            skill["proficiency"] = max(0, skill.get("proficiency", 50) - 5)

        # Store usage context
        skill.setdefault("usage_log", []).append({
            "context": context[:200],
            "success": success,
            "at": datetime.now().isoformat(),
        })
        skill["usage_log"] = skill["usage_log"][-20:]

        self._save()
        return {"success": True, "proficiency": skill["proficiency"]}

    def get_skills(self) -> List[Dict[str, Any]]:
        """Get all learned skills with proficiency."""
        return sorted(
            self._skills.values(),
            key=lambda s: (s.get("proficiency", 0), s.get("use_count", 0)),
            reverse=True,
        )

    def get_skill(self, skill_id: str) -> Optional[Dict[str, Any]]:
        """Get details of a specific skill."""
        return self._skills.get(skill_id)

    def delete_skill(self, skill_id: str) -> Dict[str, Any]:
        """Delete a learned skill."""
        skill = self._skills.pop(skill_id, None)
        if not skill:
            return {"success": False, "error": "Skill not found"}
        self._save()
        return {"success": True, "deleted": skill.get("name", skill_id)}

    async def suggest_skills(self, conversation_context: str = "") -> List[Dict[str, Any]]:
        """Use LLM to suggest what skills might be useful to learn."""
        try:
            from services.llm_gateway import llm_gateway
            existing = [s.get("name", "") for s in self._skills.values()]
            existing_str = ", ".join(existing[:15]) if existing else "None yet"
            prompt = (
                f"Based on this context, suggest 3-5 skills the AI assistant should learn.\n"
                f"Already known skills: {existing_str}\n"
                f"Context: {conversation_context[:500]}\n"
                "Return ONLY a JSON array: [{\"name\": \"skill name\", \"description\": \"what it does\", "
                "\"source\": \"reflection\"}]. No explanation."
            )
            raw = await llm_gateway.generate_content(prompt, temperature=0.7)
            if raw:
                cleaned = raw.strip()
                if cleaned.startswith("```"):
                    cleaned = cleaned.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
                items = json.loads(cleaned)
                if isinstance(items, list):
                    return items[:5]
        except Exception:
            pass
        return []

    async def improve_skill(self, skill_id: str, new_example: Dict[str, Any]) -> Dict[str, Any]:
        """Add an example to a skill and bump proficiency."""
        skill = self._skills.get(skill_id)
        if not skill:
            return {"success": False, "error": "Skill not found"}

        skill.setdefault("examples", []).append({
            **new_example,
            "added_at": datetime.now().isoformat(),
        })
        skill["proficiency"] = min(100, skill.get("proficiency", 50) + 5)
        skill["use_count"] = skill.get("use_count", 0) + 1
        skill["last_used"] = datetime.now().isoformat()

        self._save()
        return {"success": True, "proficiency": skill["proficiency"]}

    def get_usage_stats(self) -> Dict[str, Any]:
        """Get most/least used skills stats."""
        skills = list(self._skills.values())
        if not skills:
            return {"total": 0, "most_used": [], "least_used": [], "avg_proficiency": 0}

        sorted_by_use = sorted(skills, key=lambda s: s.get("use_count", 0), reverse=True)
        avg_prof = sum(s.get("proficiency", 0) for s in skills) / len(skills) if skills else 0

        return {
            "total": len(skills),
            "total_uses": sum(s.get("use_count", 0) for s in skills),
            "avg_proficiency": round(avg_prof, 1),
            "most_used": [
                {"name": s["name"], "use_count": s.get("use_count", 0), "proficiency": s.get("proficiency", 0)}
                for s in sorted_by_use[:5]
            ],
            "least_used": [
                {"name": s["name"], "use_count": s.get("use_count", 0), "proficiency": s.get("proficiency", 0)}
                for s in sorted_by_use[-5:]
            ],
            "by_source": self._count_by_source(skills),
        }

    def _count_by_source(self, skills: List[Dict[str, Any]]) -> Dict[str, int]:
        counts: Dict[str, int] = {}
        for s in skills:
            src = s.get("source", "unknown")
            counts[src] = counts.get(src, 0) + 1
        return counts

    def export_skills(self) -> Dict[str, Any]:
        """Export all skills as JSON-serializable dict."""
        return {"skills": list(self._skills.values()), "exported_at": datetime.now().isoformat()}

    def import_skills(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Import skills from JSON data."""
        imported = 0
        skipped = 0
        skills = data.get("skills", []) if isinstance(data, dict) else []
        for skill in skills:
            name = skill.get("name", "")
            # Check duplicate by name
            duplicate = False
            for existing in self._skills.values():
                if existing.get("name", "").lower() == name.lower():
                    duplicate = True
                    break
            if duplicate:
                skipped += 1
                continue

            skill_id = skill.get("id") or uuid.uuid4().hex[:8]
            self._skills[skill_id] = {
                "id": skill_id,
                "name": name,
                "description": skill.get("description", ""),
                "source": skill.get("source", "imported"),
                "proficiency": skill.get("proficiency", 50),
                "examples": skill.get("examples", []),
                "last_used": skill.get("last_used"),
                "use_count": skill.get("use_count", 0),
                "created_at": skill.get("created_at", datetime.now().isoformat()),
            }
            imported += 1

        self._save()
        return {"success": True, "imported": imported, "skipped": skipped}


# Global singleton
skill_learner = SkillLearner()
