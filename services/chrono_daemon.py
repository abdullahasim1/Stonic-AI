"""
ChronoDaemon — Memory Brain 4.0 Proactive Care & Milestone Engine
Runs background tasks for proactive companion care, memory consolidation,
birthday reminders, late-night coding check-ins, and dream-like memory organization.
"""

import asyncio
import time
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List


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
        self._proactive_callbacks: List = []

        # Intervals (seconds)
        self.MILESTONE_CHECK_INTERVAL = 3600  # Every 1 hour
        self.CONSOLIDATION_INTERVAL = 21600   # Every 6 hours (dream cycle)
        self.SPACED_REP_INTERVAL = 7200       # Every 2 hours
        self.HEALTH_CHECK_INTERVAL = 1800     # Every 30 minutes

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

                await asyncio.sleep(30)  # Check every 30 seconds

            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"ChronoDaemon loop error: {e}")
                await asyncio.sleep(60)

    async def _check_milestones(self):
        """Check for upcoming and past milestones (birthdays, anniversaries, events)."""
        try:
            from agents.memory_db import memory_db

            now = datetime.now()
            today_str = now.strftime("%Y-%m-%d")

            # Check for known important dates from memory
            important_dates = {
                "02-20": {"event": "Abdullah's Birthday", "type": "birthday"},
                "06-09": {"event": "Maryam's Birthday", "type": "birthday"},
                "09-14": {"event": "Aman's China Return", "type": "milestone"},
            }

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

    def get_status(self) -> Dict[str, Any]:
        """Return ChronoDaemon status."""
        return {
            "running": self._running,
            "last_milestone_check": self._last_milestone_check,
            "last_consolidation": self._last_consolidation,
            "last_spaced_repetition": self._last_spaced_repetition,
            "last_health_check": self._last_health_check,
            "callbacks_registered": len(self._proactive_callbacks)
        }


# Singleton instance
chrono_daemon = ChronoDaemon()
