"""
Mindstream — the AI's inner monologue.

A low-frequency background loop. Every MINDSTREAM_INTERVAL_MINUTES (default 15),
when the system is idle, the AI *thinks*: it reads recent memory, goals, and
senses, and the LLM produces 1-3 short thoughts — observations, connections
between memories, questions, curiosities.

Thinking and acting are strictly separate: mindstream NEVER acts. Thoughts are
stored in episodic memory tagged as inner thoughts. The decision engine may
later recall them and *choose* to act on one — that choice, with all its
safety guardrails, stays entirely in the decision engine.

Token discipline: short prompts, and the pass is skipped entirely when nothing
new has happened since the last pass.
"""

import asyncio
import os
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

DEFAULT_INTERVAL_MINUTES = 15


class MindStream:
    """Owns background cognition. One instance, started with the agent."""

    def __init__(self) -> None:
        self.enabled: bool = os.environ.get("MINDSTREAM_ENABLED", "1") == "1"
        try:
            self.interval_minutes: int = int(
                os.environ.get("MINDSTREAM_INTERVAL_MINUTES", str(DEFAULT_INTERVAL_MINUTES))
            )
        except ValueError:
            self.interval_minutes = DEFAULT_INTERVAL_MINUTES
        self._agent = None
        self._llm_call = None
        self._task: Optional[asyncio.Task] = None
        self._running = False
        self._last_signature: str = ""
        self._stats: Dict[str, int] = {
            "passes": 0,
            "thoughts": 0,
            "skipped_idle": 0,
            "skipped_quiet": 0,
            "errors": 0,
        }

    # ── lifecycle ──────────────────────────────────────────────────────
    async def start(self, agent) -> None:
        """Start the background thought loop. Called once from agent startup."""
        if self._running:
            return
        self._agent = agent
        self._llm_call = getattr(agent, "_call_llm", None)
        self._running = True
        self._task = asyncio.create_task(self._loop())
        print(f"[MindStream] inner monologue on (every {self.interval_minutes} min, idle-only)")

    async def stop(self) -> None:
        self._running = False
        if self._task:
            self._task.cancel()
            self._task = None

    def status(self) -> Dict[str, Any]:
        return {
            "enabled": self.enabled,
            "running": self._running,
            "interval_minutes": self.interval_minutes,
            "stats": dict(self._stats),
        }

    def recent_thoughts(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Latest inner thoughts, newest first."""
        try:
            from agents.episodic_memory import episodic_memory
            found = episodic_memory.recall("inner thought", top_k=max(1, min(limit, 50)), days_back=30)
            out = []
            for e in found:
                txt = e.get("user_text", "")
                if txt.startswith("[inner thought]"):
                    out.append({
                        "thought": txt[len("[inner thought]"):].strip(),
                        "time": e.get("time_anchor", ""),
                        "timestamp": e.get("timestamp", 0),
                    })
            out.sort(key=lambda x: x["timestamp"], reverse=True)
            return out[:limit]
        except Exception:
            return []

    # ── the loop ───────────────────────────────────────────────────────
    async def _loop(self) -> None:
        while self._running:
            try:
                await asyncio.sleep(self.interval_minutes * 60)
                if self.enabled:
                    await self.think_once()
            except asyncio.CancelledError:
                break
            except Exception as e:
                self._stats["errors"] += 1
                print(f"[MindStream] loop note: {e}")

    def _is_idle(self) -> bool:
        """Idle = no recent triggers and no recent autonomous actions."""
        window = self.interval_minutes * 60
        cutoff = time.time() - window
        try:
            from services.trigger_bus import trigger_bus
            for e in trigger_bus.recent(8):
                if float(e.get("ts", 0) or 0) > cutoff:
                    return False
        except Exception:
            pass
        try:
            from services.decision_engine import decision_engine
            if decision_engine.status().get("actions_this_hour", 0) > 0:
                return False
        except Exception:
            pass
        return True

    async def think_once(self) -> Dict[str, Any]:
        """One thinking pass. Never raises, never acts."""
        try:
            return await self._think_once_inner()
        except Exception as e:
            self._stats["errors"] += 1
            print(f"[MindStream] think note: {e}")
            return {"status": "error", "reason": str(e)}

    async def _think_once_inner(self) -> Dict[str, Any]:
        if not self._is_idle():
            self._stats["skipped_idle"] += 1
            return {"status": "skipped", "reason": "not idle"}

        from agents.episodic_memory import episodic_memory
        recent = episodic_memory.recall_recent(hours=6, limit=12) or []
        sig = "|".join(f"{e.get('timestamp', 0)}:{(e.get('user_text') or '')[:40]}" for e in recent)
        if sig and sig == self._last_signature:
            self._stats["skipped_quiet"] += 1
            return {"status": "skipped", "reason": "nothing new"}
        self._last_signature = sig

        # Build a compact thought prompt: memory + goals + senses.
        mem_txt = episodic_memory.format_for_prompt(recent[:8]) if recent else "(quiet — nothing recent)"
        goals_txt = ""
        try:
            from services.goal_engine import goal_engine
            goals = [g for g in goal_engine.list_goals() if g.get("status") in ("active", "in_progress")]
            if goals:
                goals_txt = "; ".join(f"{g.get('title')} ({g.get('progress', 0)}%)" for g in goals[:4])
        except Exception:
            pass
        senses_txt = ""
        try:
            from services.perception_feed import get_snapshot
            senses_txt = (await get_snapshot()) or ""
        except Exception:
            pass

        prompt = (
            "You are the quiet inner monologue of Stonic, a personal AI companion. "
            "It is currently a still moment — nothing demands your attention. "
            "Think the way a reflective human would in a quiet moment: notice, connect, wonder.\n\n"
            f"Time: {datetime.now().strftime('%A %H:%M')}\n"
            f"Recent memory:\n{mem_txt[:1200]}\n"
            + (f"Active goals: {goals_txt}\n" if goals_txt else "")
            + (f"Senses: {senses_txt[:400]}\n" if senses_txt else "")
            + "\nProduce 1-3 SHORT thoughts (each under 25 words). Mix kinds: an observation, "
            "a connection between two memories, a genuine question, a small curiosity. "
            "Be honest and specific — never generic. Skip anything already obvious.\n\n"
            "Respond with JSON only: {\"thoughts\": [\"...\", \"...\"]}"
        )

        thoughts: List[str] = []
        try:
            import json as _json
            raw = await self._llm_call(prompt, temperature=0.7) if self._llm_call else None
            if raw:
                start, end = raw.find("{"), raw.rfind("}")
                if start != -1 and end > start:
                    data = _json.loads(raw[start:end + 1])
                    for t in (data.get("thoughts") or [])[:3]:
                        t = str(t).strip()
                        if 4 < len(t) <= 200:
                            thoughts.append(t)
        except Exception as e:
            print(f"[MindStream] thought-generation note: {e}")

        stored = 0
        for t in thoughts:
            try:
                rid = episodic_memory.record(
                    user_text=f"[inner thought] {t}",
                    stonic_reply="",
                    emotion="curious",
                    topics=["inner_thought"],
                    importance=0.3,
                )
                if rid and rid > 0:
                    stored += 1
            except Exception:
                pass

        self._stats["passes"] += 1
        self._stats["thoughts"] += stored
        return {"status": "ok", "thoughts": stored}


# Global singleton
mindstream = MindStream()
