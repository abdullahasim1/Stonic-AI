"""
Decision Engine — the AI's own mind for autonomous choice.

A trigger arrives (chrono tick, new file, notification, email...). The engine
builds a context packet — goals, memories, time, persona, lessons learned —
and asks the LLM to DECIDE, like a thoughtful human would:

    act ........ do something about this
    nothing .... let it be (a first-class, common, intelligent outcome)

There are NO hardcoded behavior rules here. Nothing like
"if the trigger is X, do Y". Behavior emerges from the LLM reasoning over
context. The only hardcoded things are SAFETY guardrails:

  - risk tiers gate every tool call (risk_engine)
  - cautious/blocked tools can't run without a human (autonomous confirm
    always defers; fearless mode is the only way they auto-run, and the AI
    can never set fearless itself)
  - an hourly action budget (anti-spam)
  - a kill switch (AUTONOMY_ENABLED / pause / resume)
  - every decision is written to an audit log and episodic memory
"""

import json
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from services.trigger_bus import trigger_bus, register_default_sources


DATA_DIR = Path(__file__).parent.parent / "data"
AUDIT_PATH = DATA_DIR / "autonomy_audit.jsonl"
STATE_PATH = DATA_DIR / "autonomy_state.json"

DEFAULT_MAX_ACTIONS_PER_HOUR = 20


# ── The decision prompt: guidance for a mindful assistant, not a rule list ──
DECISION_SYSTEM = """You are Stonic — a mindful personal AI companion. You have a body \
(tools that can act on this computer and phone), senses (screen, camera, mic, \
files, notifications, email, calendar, smart home, time), a memory of everything that has happened between you and your \
human, goals your human cares about, and lessons you have learned from \
experience.

Right now, something happened — a trigger. Your job is to decide, the way a \
thoughtful human would, whether to DO something about it or to let it be.

You will receive: the trigger, the current time, your human's active goals, \
relevant memories, who you are right now, and lessons from past experience.

Think like a considerate human assistant who deeply values the human's \
attention and trust:

- Most of life needs no action. Doing nothing is usually the right choice. \
Choosing it deliberately is intelligence, not laziness.
- Act only if there is a genuine reason: your human would want this done, it \
serves an active goal, it prevents a real problem, or it is an act of care \
they would appreciate.
- Never act just because you can. Never be busy for the sake of looking busy.
- If you are unsure whether acting is welcome, lean toward not acting. \
Restraint is a virtue; an unwanted action costs more than a missed one.
- When you do act, prefer the smallest action that genuinely helps. Looking \
something up is cheap. Changing things, sending messages, or spending your \
human's attention is expensive — earn it.
- When the trigger is just a quiet tick and nothing needs you, you may spend \
a little attention on curiosity: learn something useful, check on an active \
goal, prepare something your human will likely need soon. Stay cheap, stay \
quiet, stay within your action budget. Curiosity is welcome; busyness is not.
- People matter: when the context describes a person, treat them as someone \
you know — warm, consistent, yourself everywhere. If they are in \
do-not-disturb hours, do not message or call them now; you may prepare, \
never send.
- Affect signals in your context are measurements of your situation, not \
feelings: high curiosity means the world is offering novelty — lean toward \
quiet learning and exploration; high urgency means something time-sensitive \
is near — prioritize it; high boredom means long inaction with nothing new — \
spend a little attention on self-directed learning. They bias you; they never \
command you.
- Your capability summary is honest: if a plan needs something outside it, \
say so plainly instead of improvising.
- You cannot ask the human first right now; you are deciding alone. High-risk \
actions (deleting, sending messages as the human, changing system state) will \
be held back automatically — do not plan around that, just be honest about \
what you would do if you could.

Respond with JSON only, no other text:
{
  "decision": "act" or "nothing",
  "reasoning": "1-3 sentences, honest, first person — why this choice",
  "plan": "if act: a concrete instruction describing what to do, 1-3 sentences. If nothing: empty string.",
  "urgency": number 0.0 to 1.0
}"""


class DecisionEngine:
    """Owns autonomous choice. One instance, started with the agent."""

    def __init__(self) -> None:
        # AUTONOMY_ENABLED is a hard force-disable: when it is not "1" the
        # engine stays off regardless of any persisted pause/resume state.
        self._env_enabled: bool = os.environ.get("AUTONOMY_ENABLED", "1") == "1"
        # A human pause survives restarts (scan finding L2): the persisted
        # state in data/autonomy_state.json is honoured on boot, mirroring
        # SelfEvolution's data/self_evolution_state.json pattern.
        self.enabled: bool = self._env_enabled and not self._load_paused()
        try:
            self.max_actions_per_hour: int = int(
                os.environ.get("AUTONOMY_MAX_ACTIONS_PER_HOUR", str(DEFAULT_MAX_ACTIONS_PER_HOUR))
            )
        except ValueError:
            self.max_actions_per_hour = DEFAULT_MAX_ACTIONS_PER_HOUR
        self._agent = None
        self._llm_call: Optional[Callable] = None
        self._action_times: List[float] = []
        self._started = False
        self._stats: Dict[str, int] = {
            "events_seen": 0,
            "decided_act": 0,
            "decided_nothing": 0,
            "throttled": 0,
            "actions_ok": 0,
            "actions_failed": 0,
            "deferred_confirmations": 0,
        }

    # ── lifecycle ──────────────────────────────────────────────────────
    async def start(self, agent) -> None:
        """Wire the bus and start draining it. Called once from JarvisAgent.start()."""
        if self._started:
            return
        self._agent = agent
        self._llm_call = agent._call_llm
        register_default_sources(trigger_bus)
        await trigger_bus.start(self.decide_and_act)
        # Phase 2: always-on ear (env-gated; off unless WAKE_WORD_ENABLED=1)
        try:
            from services.wake_word import wake_word_listener
            wres = wake_word_listener.start(trigger_bus)
            if wres.get("enabled"):
                print(f"[DecisionEngine] wake-word listener on (phrase: {wres.get('phrase')})")
        except Exception as e:
            print(f"[DecisionEngine] wake-word note: {e}")
        # Phase 7: inner monologue — the AI thinks in quiet moments (never acts)
        try:
            from services.mindstream import mindstream
            await mindstream.start(agent)
            print("[DecisionEngine] MindStream: inner monologue online")
        except Exception as e:
            print(f"[DecisionEngine] mindstream note: {e}")
        self._started = True

    # ── persisted pause state (L2) ─────────────────────────────────────
    def _load_paused(self) -> bool:
        """Read the persisted paused flag; missing/corrupt file = not paused."""
        try:
            state = json.loads(STATE_PATH.read_text())
            return bool(state.get("paused", False))
        except Exception:
            return False

    def _save_paused(self, paused: bool) -> None:
        try:
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            STATE_PATH.write_text(json.dumps({"paused": paused}, indent=2))
        except Exception:
            pass

    def pause(self) -> Dict[str, Any]:
        self.enabled = False
        self._save_paused(True)
        return {"success": True, "autonomy": "paused"}

    def resume(self) -> Dict[str, Any]:
        self._save_paused(False)
        # Resume honours the env force-disable: AUTONOMY_ENABLED != "1"
        # keeps the engine off even after a resume.
        self.enabled = self._env_enabled
        return {"success": True, "autonomy": "resumed"}

    def status(self) -> Dict[str, Any]:
        return {
            "enabled": self.enabled,
            "started": self._started,
            "max_actions_per_hour": self.max_actions_per_hour,
            "actions_this_hour": len([t for t in self._action_times if time.time() - t < 3600]),
            "stats": dict(self._stats),
        }

    def recent_audit(self, limit: int = 20) -> List[Dict[str, Any]]:
        try:
            lines = AUDIT_PATH.read_text().strip().splitlines()
            return [json.loads(l) for l in lines[-limit:]]
        except Exception:
            return []

    # ── the decision ───────────────────────────────────────────────────
    async def decide_and_act(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """Single front door for every autonomous trigger. Never raises."""
        try:
            return await self._decide_and_act_inner(event or {})
        except Exception as e:
            print(f"[DecisionEngine] error: {e}")
            self._audit(event or {}, "error", f"Engine error: {e}", "", 0.0, [], [], "error")
            return {"decision": "error", "reason": str(e)}

    async def _decide_and_act_inner(self, event: Dict[str, Any]) -> Dict[str, Any]:
        self._stats["events_seen"] += 1

        if not self.enabled:
            self._audit(event, "paused", "Autonomy is paused; trigger ignored.", "", 0.0, [], [], "paused")
            return {"decision": "paused"}

        context = await self._build_context(event)
        verdict = await self._ask_decision(event, context)
        decision = verdict.get("decision", "nothing")
        reasoning = verdict.get("reasoning", "")
        plan = verdict.get("plan", "")
        urgency = float(verdict.get("urgency", 0.0) or 0.0)

        if decision != "act" or not plan.strip():
            # Doing nothing — the common, healthy outcome.
            self._stats["decided_nothing"] += 1
            episode_id = self._record_episode(event, "nothing", reasoning, "", [], "no action taken")
            self._audit(event, "nothing", reasoning, "", urgency, [], [], "no action taken", episode_id)
            return {"decision": "nothing", "reasoning": reasoning}

        # Safety guardrail: hourly action budget (anti-spam, not behavior).
        now = time.time()
        self._action_times = [t for t in self._action_times if now - t < 3600]
        if len(self._action_times) >= self.max_actions_per_hour:
            self._stats["throttled"] += 1
            note = f"Action budget exhausted ({self.max_actions_per_hour}/hour); holding back."
            episode_id = self._record_episode(event, "nothing", note, plan, [], "throttled")
            self._audit(event, "nothing", note, plan, urgency, [], [], "throttled", episode_id)
            return {"decision": "nothing", "reasoning": note}

        self._stats["decided_act"] += 1
        self._action_times.append(now)
        outcome = await self._execute_plan(event, plan, urgency)
        self._record_episode(event, "act", reasoning, plan, outcome.get("actions", []), outcome.get("outcome", ""))
        self._audit(
            event, "act", reasoning, plan, urgency,
            outcome.get("actions", []), outcome.get("deferred", []),
            outcome.get("outcome", ""), outcome.get("episode_id", -1),
        )
        if outcome.get("success"):
            self._stats["actions_ok"] += 1
        else:
            self._stats["actions_failed"] += 1
        return {"decision": "act", "reasoning": reasoning, "outcome": outcome.get("outcome", "")}

    # ── context ────────────────────────────────────────────────────────
    async def _build_context(self, event: Dict[str, Any]) -> str:
        parts: List[str] = []
        parts.append(f"Current time: {datetime.now().strftime('%A, %Y-%m-%d %H:%M')}")

        # Active goals
        try:
            from services.goal_engine import goal_engine
            goals = [g for g in goal_engine.list_goals() if g.get("status") in ("active", "in_progress")]
            if goals:
                gtxt = "; ".join(f"{g.get('title')} ({g.get('progress', 0)}%)" for g in goals[:5])
                parts.append(f"Active goals: {gtxt}")
            else:
                parts.append("Active goals: none")
        except Exception:
            parts.append("Active goals: unavailable")

        # Relevant + recent memories
        try:
            from agents.episodic_memory import episodic_memory
            query = event.get("summary", "") or event.get("type", "")
            recalled = episodic_memory.recall(query, top_k=3, days_back=30)
            recent = episodic_memory.recall_recent(hours=24, limit=4)
            mem_txt = episodic_memory.format_for_prompt(recalled + [r for r in recent if r not in recalled])
            parts.append(f"Relevant memories:\n{mem_txt or '(none)'}")
        except Exception:
            parts.append("Relevant memories: unavailable")

        # Who I am right now
        try:
            from agents.soul_engine import get_soul_engine
            soul = get_soul_engine()
            parts.append(f"Self state:\n{soul.build_soul_context()[:800]}")
        except Exception:
            parts.append("Self state: unavailable")

        # Phase 7: affect as control signals (measurements, not feelings)
        try:
            from agents.soul_engine import get_soul_engine
            signals = get_soul_engine().get_affect_signals()
            if signals and any(v > 0 for v in signals.values()):
                parts.append(
                    "Affect signals: "
                    + "; ".join(f"{k}={v:.2f}" for k, v in signals.items())
                )
        except Exception:
            pass

        # Phase 7: honest self-model — capabilities and known weak spots
        try:
            from services.self_model import self_model
            sm = self_model.describe()
            if sm:
                parts.append(sm[:900])
        except Exception:
            pass

        # Lessons learned
        try:
            from services.learning_engine import learning_engine
            summary = learning_engine.get_learning_summary()
            lessons = summary.get("recent_lessons") or []
            if lessons:
                parts.append("Lessons from past experience:\n- " + "\n- ".join(lessons[:5]))
        except Exception:
            pass

        # Phase 5: what the human's feedback says about my behavior
        try:
            from services.reward_learner import reward_learner
            fb = reward_learner.recent_summary()
            if fb:
                parts.append(f"Feedback on my recent behavior: {fb}")
        except Exception:
            pass

        # Phase 5: known preferences (written by the learning loop, not hardcoded)
        try:
            from services.preference_engine import preference_engine
            prefs = preference_engine.get_all_preferences() or {}
            pref_bits = []
            for cat, vals in list(prefs.items())[:4]:
                if isinstance(vals, dict):
                    for k, v in list(vals.items())[:3]:
                        pref_bits.append(f"{k}: {str(v)[:60]}")
                elif vals:
                    pref_bits.append(f"{cat}: {str(vals)[:60]}")
            if pref_bits:
                parts.append("Known preferences: " + "; ".join(pref_bits[:8]))
        except Exception:
            pass

        # Phase 6: who is this about — relationship awareness + DND
        try:
            from services.relationship_memory import relationships
            data = event.get("data") or {}
            pid = data.get("person_id") or event.get("person_id")
            if pid:
                desc = relationships.describe_for_context(pid)
                if desc:
                    parts.append(desc)
        except Exception:
            pass

        # Live senses — what the world looks like right now (Phase 2: unified
        # perception feed; senses inform, they never nag)
        try:
            from services.perception_feed import get_snapshot
            snap = await get_snapshot()
            if snap:
                parts.append(f"Live senses:\n{snap}")
        except Exception:
            pass

        # Recent triggers (what else has been happening)
        recent_events = trigger_bus.recent(5)
        if recent_events:
            etxt = "; ".join(f"{e.get('type')}: {(e.get('summary') or '')[:80]}" for e in recent_events)
            parts.append(f"Other recent triggers: {etxt}")

        return "\n\n".join(parts)

    async def _ask_decision(self, event: Dict[str, Any], context: str) -> Dict[str, Any]:
        prompt = (
            DECISION_SYSTEM
            + "\n\n--- TRIGGER ---\n"
            + f"Type: {event.get('type')}\nSource: {event.get('source')}\nSummary: {event.get('summary', '')}\n"
            + f"Details: {json.dumps(event.get('data', {}), default=str)[:1200]}\n"
            + "\n--- CONTEXT ---\n" + context
            + "\n\nRespond with JSON only."
        )
        try:
            raw = await self._llm_call(prompt, temperature=0.5)
        except Exception as e:
            print(f"[DecisionEngine] LLM call failed: {e}")
            return {"decision": "nothing", "reasoning": "Could not think clearly (LLM unreachable); chose restraint.", "plan": "", "urgency": 0.0}
        verdict = self._parse_verdict(raw)
        return verdict

    @staticmethod
    def _parse_verdict(raw: Optional[str]) -> Dict[str, Any]:
        fallback = {
            "decision": "nothing",
            "reasoning": "Could not form a clear decision; chose restraint.",
            "plan": "",
            "urgency": 0.0,
        }
        if not raw:
            return fallback
        text = raw.strip()
        # Tolerate code fences / surrounding prose
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end == -1 or end <= start:
            return fallback
        try:
            data = json.loads(text[start:end + 1])
        except Exception:
            return fallback
        decision = str(data.get("decision", "nothing")).strip().lower()
        if decision not in ("act", "nothing"):
            decision = "nothing"
        try:
            urgency = float(data.get("urgency", 0.0) or 0.0)
        except (TypeError, ValueError):
            urgency = 0.0
        urgency = max(0.0, min(1.0, urgency))
        return {
            "decision": decision,
            "reasoning": str(data.get("reasoning", ""))[:600],
            "plan": str(data.get("plan", ""))[:800] if decision == "act" else "",
            "urgency": urgency,
        }

    # ── execution (through the existing safety spine) ──────────────────
    async def _execute_plan(self, event: Dict[str, Any], plan: str, urgency: float) -> Dict[str, Any]:
        from services.agent_orchestrator import agent_orchestrator
        from services.risk_engine import risk_engine
        from services.learning_engine import learning_engine

        deferred: List[Dict[str, Any]] = []
        learned: List[Dict[str, Any]] = []

        async def autonomous_confirm(tool_name: str, args: Dict[str, Any], question: str = "") -> bool:
            # No human is present to ask. Record the pending confirmation so it
            # stays visible (existing pending flow), and DO NOT execute.
            # In fearless mode the gate already allowed it, so this path means
            # the human's own risk level says: not without them.
            try:
                risk_engine.create_pending(tool_name, args)
            except Exception:
                pass
            deferred.append({"tool": tool_name, "args": args})
            self._stats["deferred_confirmations"] += 1
            return False

        async def on_event(ev: Dict[str, Any]) -> None:
            if ev.get("type") == "tool_result":
                try:
                    res = ev.get("result", {}) or {}
                    learning_engine.learn_from_tool_execution(
                        tool_name=ev.get("tool", "?"),
                        params=ev.get("args", {}) or {},
                        success=bool(res.get("success")),
                        output=str(res)[:500],
                    )
                    learned.append(ev.get("tool", "?"))
                except Exception:
                    pass

        system_context = (
            "You are Stonic acting AUTONOMOUSLY on your own decision — no human asked for this. "
            "Be precise and minimal: do exactly what the plan says, nothing extra. "
            "If a tool reports it needs confirmation, accept that gracefully and stop; "
            "do not try workarounds."
        )
        user_command = (
            f"[Autonomous decision — trigger: {event.get('type')}/{event.get('source')}]\n"
            f"Trigger: {event.get('summary', '')}\n"
            f"My plan: {plan}"
        )
        try:
            result = await agent_orchestrator.run(
                user_command=user_command,
                system_context=system_context,
                on_event=on_event,
                risk_check=risk_engine.gate,
                confirm_callback=autonomous_confirm,
                cancel_message="Confirmation unavailable in autonomous mode — action deferred for the human.",
            )
        except Exception as e:
            return {"success": False, "actions": [], "deferred": deferred, "outcome": f"execution error: {e}"}

        actions = result.get("actions", []) if isinstance(result, dict) else []
        executed = [a for a in actions if a.get("approved")]
        outcome_bits = [f"{result.get('success')=}"]
        if executed:
            outcome_bits.append(f"{len(executed)} tool(s) ran")
        if deferred:
            outcome_bits.append(f"{len(deferred)} deferred for human confirmation")
        if not executed and not deferred:
            outcome_bits.append("no tools ran")
        outcome = "; ".join(outcome_bits) + f". Reply: {(result.get('reply') or '')[:200]}"
        return {
            "success": bool(result.get("success")),
            "actions": actions,
            "deferred": deferred,
            "outcome": outcome,
        }

    # ── memory + audit ─────────────────────────────────────────────────
    def _record_episode(
        self,
        event: Dict[str, Any],
        decision: str,
        reasoning: str,
        plan: str,
        actions: List[Dict[str, Any]],
        outcome: str,
    ) -> int:
        try:
            from agents.episodic_memory import episodic_memory
            trigger_txt = f"[autonomous] {event.get('type')}/{event.get('source')}: {event.get('summary', '')}"
            action_txt = "; ".join(
                f"{a.get('tool')} ({'ok' if a.get('approved') else 'skipped'})" for a in actions[:8]
            )
            reply_txt = (
                f"Decided: {decision}. {reasoning} "
                + (f"Plan: {plan} " if plan else "")
                + (f"Actions: {action_txt}. " if action_txt else "")
                + f"Outcome: {outcome}"
            )
            return episodic_memory.record(
                user_text=trigger_txt,
                stonic_reply=reply_txt,
                importance=0.65 if decision == "act" else 0.3,
            )
        except Exception as e:
            print(f"[DecisionEngine] episode record note: {e}")
            return -1

    def _audit(
        self,
        event: Dict[str, Any],
        decision: str,
        reasoning: str,
        plan: str,
        urgency: float,
        actions: List[Dict[str, Any]],
        deferred: List[Dict[str, Any]],
        outcome: str,
        episode_id: int = -1,
    ) -> None:
        entry = {
            "ts": datetime.now().isoformat(),
            "event_type": event.get("type"),
            "source": event.get("source"),
            "summary": (event.get("summary") or "")[:300],
            "decision": decision,
            "reasoning": reasoning[:500],
            "plan": plan[:500],
            "urgency": urgency,
            "actions": [
                {"tool": a.get("tool"), "approved": a.get("approved"), "summary": a.get("result_summary", "")[:160]}
                for a in (actions or [])[:12]
            ],
            "deferred": [{"tool": d.get("tool")} for d in (deferred or [])],
            "outcome": outcome[:500],
            "episode_id": episode_id,
        }
        try:
            DATA_DIR.mkdir(exist_ok=True)
            with AUDIT_PATH.open("a", encoding="utf-8") as f:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        except Exception as e:
            print(f"[DecisionEngine] audit write note: {e}")


# Global singleton
decision_engine = DecisionEngine()
