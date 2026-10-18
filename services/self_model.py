"""
SelfModel — the AI's honest model of itself.

A maintained inventory of what the AI *can* do (from the tool registry and
learned skills) and what it has *failed* at (from episodic memory). When a
recurring failure blocks progress toward a goal, it surfaces as a learning
gap for the skill learner.

This is capability awareness, not vanity: the point is knowing
"I can't do X reliably" *before* promising it — the way a thoughtful human
knows their own limits.
"""

from typing import Any, Dict, List


class SelfModel:
    """Honest capability inventory. Computed on demand; nothing is asserted
    without evidence from tools that exist or failures that happened."""

    def capabilities(self) -> List[str]:
        """What I can do — from the tool registry and learned skills."""
        caps: List[str] = []
        try:
            from services.tool_registry import ToolRegistry
            reg = ToolRegistry()
            catalog = getattr(reg, "_catalog", None) or getattr(reg, "catalog", None) or {}
            if isinstance(catalog, dict):
                for name, spec in list(catalog.items())[:60]:
                    desc = ""
                    if isinstance(spec, dict):
                        desc = str(spec.get("description", ""))[:80]
                    caps.append(f"{name}" + (f" — {desc}" if desc else ""))
        except Exception:
            pass
        try:
            from agents.skill_registry import SkillRegistry
            sr = SkillRegistry()
            for s in sr.get_all_skills(enabled_only=True)[:30]:
                caps.append(f"skill:{s.get('name')} — {str(s.get('description', ''))[:80]}")
        except Exception:
            pass
        return caps

    def failure_history(self, days: int = 14, limit: int = 60) -> List[Dict[str, Any]]:
        """Autonomous attempts that failed, grouped by area. Evidence only."""
        out: List[Dict[str, Any]] = []
        try:
            from agents.episodic_memory import episodic_memory
            eps = episodic_memory.recall_recent(hours=days * 24, limit=limit * 3) or []
            for e in eps:
                ut = str(e.get("user_text", ""))
                sr = str(e.get("stonic_reply", ""))
                if not ut.startswith("[autonomous]"):
                    continue
                low = (ut + " " + sr).lower()
                if any(w in low for w in ("fail", "error", "couldn't", "unable", "exception", "timed out")):
                    out.append({
                        "summary": ut[:140],
                        "outcome": sr[:140],
                        "time": e.get("time_anchor", ""),
                    })
                    if len(out) >= limit:
                        break
        except Exception:
            pass
        return out

    def gaps(self) -> List[Dict[str, str]]:
        """Recurring failure areas → learning tasks for the skill learner."""
        fails = self.failure_history()
        by_area: Dict[str, List[Dict[str, Any]]] = {}
        for f in fails:
            # crude area key: first distinctive words of the summary
            words = [w for w in f["summary"].lower().replace("[autonomous]", "").split()
                     if len(w) > 4][:3]
            key = " ".join(words) or "general"
            by_area.setdefault(key, []).append(f)
        gaps = []
        for area, items in by_area.items():
            if len(items) >= 2:
                gaps.append({
                    "area": area,
                    "evidence": f"failed {len(items)}x in 14d, e.g. '{items[0]['summary'][:90]}'",
                    "suggested": f"learn or improve handling of: {area}",
                })
        return gaps[:5]

    def describe(self) -> str:
        """Compact prompt block: what I can do, what I can't do reliably."""
        caps = self.capabilities()
        lines = ["Your capabilities (what you can actually do):"]
        if caps:
            lines.append("; ".join(caps[:25]))
        else:
            lines.append("(capability inventory unavailable)")
        g = self.gaps()
        if g:
            lines.append("Known weak spots — be honest about these, do not promise what you cannot deliver:")
            for item in g:
                lines.append(f"- {item['area']}: {item['evidence']}")
        else:
            lines.append("No recurring failure patterns on record.")
        lines.append("If a plan needs something outside your capabilities, say so plainly instead of improvising.")
        return "\n".join(lines)


# Global singleton
self_model = SelfModel()
