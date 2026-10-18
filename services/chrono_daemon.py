"""
ChronoDaemon — Memory Brain 4.0 Proactive Care & Milestone Engine
Runs background tasks for proactive companion care, memory consolidation,
birthday reminders, late-night coding check-ins, and dream-like memory organization.
"""

import asyncio
import time
import json
import shutil
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List

from services.config import config


class ChronoDaemon:
    """
    Background daemon that proactively monitors time, milestones, and user habits
    to deliver warm, caring companion interactions at the right moments.
    """

    def __init__(self):
        self._running = False
        self._task = None
        self._last_milestone_check = 0
        self._last_consolidation = 0
        self._last_spaced_repetition = 0
        self._last_health_check = 0
        self._last_backup = 0
        self._last_evolution = 0
        # Self-evolution cadence: resume from the persisted timestamp so a
        # restart doesn't trigger an immediate cycle (max once per 24h;
        # see services/self_evolution.py). Not wired into the hot decision path.
        try:
            _evo_state = json.loads((Path(__file__).parent.parent / "data" / "self_evolution_state.json").read_text())
            self._last_evolution = float(_evo_state.get("last_cycle_ts", 0) or 0)
        except Exception:
            pass
        self._proactive_callbacks: List = []

        # Intervals (seconds) - from config
        self.MILESTONE_CHECK_INTERVAL = config.chrono.MILESTONE_CHECK_INTERVAL
        self.CONSOLIDATION_INTERVAL = config.chrono.CONSOLIDATION_INTERVAL
        self.SPACED_REP_INTERVAL = config.chrono.SPACED_REP_INTERVAL
        self.HEALTH_CHECK_INTERVAL = config.chrono.HEALTH_CHECK_INTERVAL
        self.BACKUP_INTERVAL = config.chrono.BACKUP_INTERVAL

        # Data directory for backups
        self._data_dir = Path(__file__).parent.parent / "data"
        self._backup_dir = self._data_dir / "backups"
        self._backup_dir.mkdir(exist_ok=True)

        # Proactive companionship state
        self._last_user_interaction = 0.0
        self._last_proactive = 0.0
        self._last_daily_checkin_day = None
        self._PROACTIVE_COOLDOWN = 45 * 60      # min 45 min between proactive msgs
        self._CODING_BREAK_AFTER = 2.5 * 3600   # coding marathon threshold

    def on_proactive_event(self, callback):
        """Register callback for proactive events (alerts, care messages)."""
        self._proactive_callbacks.append(callback)

    async def _emit_event(self, event: Dict[str, Any]):
        """Dispatch proactive event to registered callbacks."""
        for cb in self._proactive_callbacks:
            try:
                if asyncio.iscoroutinefunction(cb):
                    await cb(event)
                else:
                    cb(event)
            except Exception:
                pass

    async def start(self):
        """Start the ChronoDaemon background loop."""
        self._running = True
        self._task = asyncio.create_task(self._run_loop())
        print(" ChronoDaemon: Proactive Care & Milestone Engine Online")

    def stop(self):
        """Stop the ChronoDaemon."""
        self._running = False
        if self._task:
            self._task.cancel()

    async def _run_loop(self):
        """Main daemon loop running periodic checks."""
        while self._running:
            try:
                now = time.time()

                # 0. Proactive Companionship (checked every loop, 30s tick)
                try:
                    await self._proactive_companionship(now)
                except Exception as pc_err:
                    print(f"[Chrono] proactive note: {pc_err}")

                # 1. Milestone & Date Checks (every hour)
                if now - self._last_milestone_check >= self.MILESTONE_CHECK_INTERVAL:
                    await self._check_milestones()
                    self._last_milestone_check = now

                # 2. Memory Consolidation / Dream Cycle (every 6 hours)
                if now - self._last_consolidation >= self.CONSOLIDATION_INTERVAL:
                    await self._run_dream_consolidation()
                    self._last_consolidation = now

                # 3. Spaced Repetition Reinforcement (every 2 hours)
                if now - self._last_spaced_repetition >= self.SPACED_REP_INTERVAL:
                    await self._reinforce_memories()
                    self._last_spaced_repetition = now

                # 4. Memory Health Check (every 30 minutes)
                if now - self._last_health_check >= self.HEALTH_CHECK_INTERVAL:
                    await self._check_memory_health()
                    self._last_health_check = now

                # 5. Auto SQLite Backup (every 24 hours)
                if now - self._last_backup >= self.BACKUP_INTERVAL:
                    await self._backup_databases()
                    self._last_backup = now

                # 6. Self-evolution (Phase 8; max once per 24h — low cadence,
                #    never on the hot decision path). The module enforces its
                #    own cadence too; this gate just avoids waking it every tick.
                from services.self_evolution import EVOLUTION_INTERVAL_SECONDS
                if now - self._last_evolution >= EVOLUTION_INTERVAL_SECONDS:
                    if await self._run_self_evolution():
                        self._last_evolution = now

                await asyncio.sleep(30)  # Check every 30 seconds

            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"ChronoDaemon loop error: {e}")
                await asyncio.sleep(60)

    async def _proactive_companionship(self, now: float):
        """
        Stonic proactively checks in — fully LLM-generated (zero canned text).

        Triggers (all optional, all cooldown-gated):
          - Coding marathon: user active 2.5h+ without a break → gentle nudge
          - Daily check-in: one warm message per evening (once per day)
          - Long silence: 3h+ since last interaction → a miss-you line
        Every message is generated live with current memory + time context.
        """
        try:
            from agents.memory_db import memory_db
            from services.reply_engine import reply_engine
        except Exception:
            return

        # ── Gather signals (fail-safe defaults) ─────────────────────────────
        last_user_msg = 0.0
        try:
            recent = memory_db.get_recent_history(limit=1)
            if recent:
                ts = recent[0].get("timestamp")
                if isinstance(ts, (int, float)):
                    last_user_msg = ts
        except Exception:
            pass
        if hasattr(self, "_last_user_interaction") and self._last_user_interaction:
            last_user_msg = max(last_user_msg, self._last_user_interaction)

        now_dt = datetime.now()
        hour = now_dt.hour
        idle_secs = (now - last_user_msg) if last_user_msg else 0

        # ── Global cooldown ────────────────────────────────────────────────
        if now - self._last_proactive < self._PROACTIVE_COOLDOWN:
            return

        # ── Decide which proactive moment (if any) ─────────────────────────
        situation = None
        context = f"hour: {hour}"

        # 1) Long coding session → break nudge (only evening/night coding)
        try:
            tasks = memory_db.get_task_history(limit=5)
            recent_tools = [t.get("command", "") for t in tasks if now - float(t.get("timestamp", 0)) < self._CODING_BREAK_AFTER]
            if len(recent_tools) >= 3 and hour >= 20:
                situation = "coding_marathon_break_nudge"
                context += "; user has been issuing system commands continuously for hours"
        except Exception:
            pass

        # 2) Daily evening check-in (once per day, 17-22h window)
        today = now_dt.strftime("%Y-%m-%d")
        if not situation and 17 <= hour <= 22 and self._last_daily_checkin_day != today:
            situation = "daily_checkin"
            context += "; natural evening check-in moment"
            self._last_daily_checkin_day = today  # claim the day even on failure

        # 3) Long silence → miss-you
        if not situation and last_user_msg and idle_secs > 3 * 3600:
            situation = "long_silence_miss_you"
            context += f"; user has been away for {int(idle_secs // 3600)} hours"

        if not situation:
            return

        # ── Generate the message live (LLM only — no canned text) ──────────
        try:
            # Memory context for personalization
            current_project = memory_db.get_fact("current_project") or ""
            if current_project:
                context += f"; their current project: {current_project}"
        except Exception:
            pass

        message = await reply_engine.generate(
            situation=situation,
            context=context,
            emotion="empathetic" if "break" in situation or "silence" in situation else "happy",
        )
        if not message or len(message.strip()) < 4:
            return  # LLM down → skip silently rather than fake it

        self._last_proactive = now
        await self._emit_event({
            "type": "proactive_message",
            "situation": situation,
            "message": message.strip(),
        })

    async def _check_milestones(self):
        """Check for upcoming and past milestones from memory DB."""
        try:
            from agents.memory_db import memory_db

            now = datetime.now()
            current_md = now.strftime("%m-%d")

            # Load important dates from memory DB (user_facts with category='milestone')
            important_dates = {}
            try:
                milestones = memory_db.get_facts_by_category("milestone")
                for m in milestones:
                    key = m.get("key", "")
                    val = m.get("value", "")
                    # Expect format like "birthday_abdullah": "02-20"
                    if "-" in val and len(val) == 5:
                        important_dates[val] = {"event": key.replace("_", " ").title(), "type": "milestone"}
            except Exception:
                pass

            # Also check for birthday/anniversary facts
            try:
                birthday_facts = memory_db.get_facts_by_category("birthday")
                for b in birthday_facts:
                    val = b.get("value", "")
                    if "-" in val and len(val) == 5:
                        important_dates[val] = {"event": b.get("key", "").replace("_", " ").title(), "type": "birthday"}
            except Exception:
                pass

            # Fallback: check core facts for date patterns
            if not important_dates:
                all_facts = memory_db.get_all_facts() or []
                for f in all_facts:
                    val = f.get("value", "")
                    key = f.get("key", "")
                    if isinstance(val, str) and "-" in val and len(val) == 5:
                        try:
                            month, day = val.split("-")
                            if month.isdigit() and day.isdigit():
                                important_dates[val] = {"event": key.replace("_", " ").title(), "type": "milestone"}
                        except Exception:
                            pass

            current_md = now.strftime("%m-%d")

            # Check if today is a special date
            if current_md in important_dates:
                event_info = important_dates[current_md]
                await self._emit_event({
                    "type": "milestone_alert",
                    "subtype": event_info["type"],
                    "event": event_info["event"],
                    "message": f"Special day today: {event_info['event']}! Stonic should acknowledge with warmth."
                })

            # Check for upcoming dates (within 3 days)
            for md, info in important_dates.items():
                month, day = map(int, md.split("-"))
                try:
                    event_date = now.replace(month=month, day=day)
                    if event_date < now:
                        event_date = event_date.replace(year=now.year + 1)
                    days_until = (event_date - now).days
                    if 0 < days_until <= 3:
                        await self._emit_event({
                            "type": "milestone_reminder",
                            "subtype": info["type"],
                            "event": info["event"],
                            "days_until": days_until,
                            "message": f"{info['event']} is in {days_until} day(s)! Prepare a warm note."
                        })
                except ValueError:
                    pass

        except Exception as e:
            print(f"ChronoDaemon milestone check error: {e}")

    async def _run_dream_consolidation(self):
        """Run dream-like memory consolidation cycle."""
        try:
            from agents.memory_db import memory_db

            # Run consolidation
            result = memory_db.consolidate_memories()

            # ── Skill Reflection: Stonic learns new skills from the day ──────
            reflection_result = {"learned": 0}
            try:
                from agents.skill_registry import skill_registry
                reflection_result = await skill_registry.reflect_and_learn()
                if reflection_result.get("learned", 0) > 0:
                    await self._emit_event({
                        "type": "skill_learned",
                        "skills": reflection_result.get("skills", []),
                        "summary": reflection_result.get("summary", ""),
                    })
            except Exception as refl_err:
                print(f"[Chrono] skill reflection note: {refl_err}")

            # ── Nightly reflection: the AI reviews its own day and learns ────
            # Episode-driven (what actually happened), never rule-driven.
            try:
                from services.learning_engine import learning_engine
                nightly = await learning_engine.nightly_reflection()
                if nightly.get("lessons", 0) > 0 or nightly.get("ideas", 0) > 0:
                    await self._emit_event({
                        "type": "nightly_reflection",
                        "lessons": nightly.get("lessons", 0),
                        "preferences_written": nightly.get("preferences_written", 0),
                        "ideas": nightly.get("ideas", 0),
                        "idea_items": nightly.get("idea_items", []),
                        "message": (
                            f"Overnight reflection complete: {nightly.get('lessons', 0)} "
                            f"lesson(s) learned, {nightly.get('ideas', 0)} new idea(s) dreamed."
                        ),
                    })
            except Exception as night_err:
                print(f"[Chrono] nightly reflection note: {night_err}")

            if result.get("fragile_memories", 0) > 3:
                await self._emit_event({
                    "type": "dream_consolidation",
                    "status": "completed",
                    "fragile_count": result["fragile_memories"],
                    "health": result.get("memory_health", {}),
                    "message": f"Dream consolidation complete. {result['fragile_memories']} fragile memories detected."
                })

        except Exception as e:
            print(f"ChronoDaemon dream consolidation error: {e}")

    async def _reinforce_memories(self):
        """Reinforce memories due for spaced repetition review."""
        try:
            from agents.memory_db import memory_db

            review_items = memory_db.get_facts_for_review(limit=5)
            if review_items:
                for item in review_items:
                    # Boost strength on each review
                    memory_db.reinforce_fact(item["key"], boost=0.15)

                await self._emit_event({
                    "type": "spaced_reinforcement",
                    "reinforced_count": len(review_items),
                    "items": [f"{i['key']}: {i['value'][:50]}" for i in review_items[:3]],
                    "message": f"Spaced repetition: {len(review_items)} memories reinforced."
                })

        except Exception as e:
            print(f"ChronoDaemon spaced repetition error: {e}")

    async def _check_memory_health(self):
        """Periodic memory health check."""
        try:
            from agents.memory_db import memory_db

            health = memory_db.get_memory_health_score()
            score = health.get("overall_score", 0)

            if score < 40:
                await self._emit_event({
                    "type": "memory_health_alert",
                    "score": score,
                    "grade": health.get("health_grade", "D"),
                    "message": f"Memory health is {health.get('health_grade', 'D')} ({score}/100). Share more about yourself!"
                })

        except Exception as e:
            print(f"ChronoDaemon health check error: {e}")

    async def _backup_databases(self):
        """Auto-backup SQLite databases daily."""
        try:
            db_files = ["jarvis_memory.db", "agent_persistence.db", "skill_registry.db"]
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_count = 0

            for db_name in db_files:
                src = self._data_dir / db_name
                if src.exists():
                    backup_name = f"{db_name}.{timestamp}.bak"
                    dst = self._backup_dir / backup_name
                    shutil.copy2(str(src), str(dst))
                    backup_count += 1

            # Keep only last 7 backups per database
            for db_name in db_files:
                backups = sorted(self._backup_dir.glob(f"{db_name}.*.bak"))
                while len(backups) > 7:
                    oldest = backups.pop(0)
                    oldest.unlink(missing_ok=True)

            if backup_count > 0:
                await self._emit_event({
                    "type": "backup_complete",
                    "count": backup_count,
                    "message": f"Auto-backup complete: {backup_count} databases backed up."
                })

        except Exception as e:
            print(f"ChronoDaemon backup error: {e}")

    async def _run_self_evolution(self) -> bool:
        """Phase 8: one self-evolution cycle (detect → draft → gates → sandbox → PR).

        Low cadence (max once per 24h, gated in _run_loop and in the module).
        Never raises; returns True if a cycle actually ran.
        """
        try:
            from services.self_evolution import self_evolution
            result = await self_evolution.run_cycle()
            if result.get("ran"):
                print(f"[Chrono] self-evolution cycle: {result.get('result')}")
            return bool(result.get("ran"))
        except Exception as e:
            print(f"[Chrono] self-evolution error: {e}")
            return False

    def get_status(self) -> Dict[str, Any]:
        """Return ChronoDaemon status."""
        return {
            "running": self._running,
            "last_milestone_check": self._last_milestone_check,
            "last_consolidation": self._last_consolidation,
            "last_spaced_repetition": self._last_spaced_repetition,
            "last_health_check": self._last_health_check,
            "last_backup": self._last_backup,
            "callbacks_registered": len(self._proactive_callbacks)
        }


# Singleton instance
chrono_daemon = ChronoDaemon()
