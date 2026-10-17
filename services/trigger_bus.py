"""
Trigger Bus — one in-process pipeline for everything the AI can perceive.

Every sense feeds the SAME queue: chrono daemon ticks, new files, new
notifications, new/urgent email. The decision engine drains the queue and
decides what (if anything) to do about each trigger.

This module is pure plumbing: it moves events, it never decides anything.
"""

import asyncio
import time
from typing import Any, Callable, Dict, List, Optional


# Poll intervals (seconds) — plumbing cadence, not behavior.
POLL_INTERVALS = {
    "files": 120,
    "notifications": 180,
    "email": 300,
    "calendar": 900,      # Phase 2: upcoming events starting soon
    "smart_home": 600,    # Phase 2: device state changes
    "habits": 21600,      # Phase 4: one quiet daily-habit digest (6h cadence)
    "health": 86400,      # Phase 5: daily self-diagnosis (emits only on issues)
    "advisor": 600,       # Phase 6: proactive advisor suggestions
}


class TriggerBus:
    """Async in-process event bus with pluggable poll sources."""

    def __init__(self) -> None:
        self._queue: Optional[asyncio.Queue] = None
        self._poll_sources: List[Dict[str, Any]] = []
        self._consumer_task: Optional[asyncio.Task] = None
        self._poll_task: Optional[asyncio.Task] = None
        self._running = False
        self._recent: List[Dict[str, Any]] = []
        self._seen_ids: set = set()

    # ── publishing (sync-safe: callbacks may be sync or from any thread) ──
    def publish(self, event: Dict[str, Any]) -> None:
        try:
            event = dict(event or {})
            event.setdefault("ts", time.time())
            event.setdefault("source", "unknown")
            event.setdefault("type", "generic")
            self._recent.append(event)
            self._recent = self._recent[-50:]
            if self._queue is None:
                return
            loop = asyncio.get_running_loop()
            loop.call_soon_threadsafe(self._queue.put_nowait, event)
        except Exception:
            pass

    def recent(self, limit: int = 8) -> List[Dict[str, Any]]:
        return list(self._recent[-limit:])

    # ── poll sources ──────────────────────────────────────────────────
    def register_poll_source(
        self,
        name: str,
        poll_fn: Callable[[], Any],
        interval_s: float,
    ) -> None:
        """poll_fn may be sync or async; returns a list of event dicts (or one)."""
        self._poll_sources.append(
            {"name": name, "poll_fn": poll_fn, "interval": interval_s, "next_run": 0.0}
        )

    # ── lifecycle ──────────────────────────────────────────────────────
    async def start(self, consumer: Callable[[Dict[str, Any]], Any]) -> None:
        if self._running:
            return
        self._queue = asyncio.Queue()
        self._running = True
        self._consumer_task = asyncio.create_task(self._consume_loop(consumer))
        self._poll_task = asyncio.create_task(self._poll_loop())

    async def stop(self) -> None:
        self._running = False
        for t in (self._consumer_task, self._poll_task):
            if t:
                t.cancel()

    async def _consume_loop(self, consumer) -> None:
        while self._running:
            try:
                event = await self._queue.get()
            except asyncio.CancelledError:
                break
            try:
                res = consumer(event)
                if asyncio.iscoroutine(res):
                    await res
            except Exception as e:
                print(f"[TriggerBus] consumer error: {e}")
            finally:
                try:
                    self._queue.task_done()
                except Exception:
                    pass

    async def _poll_loop(self) -> None:
        while self._running:
            try:
                now = time.time()
                for src in self._poll_sources:
                    if now < src["next_run"]:
                        continue
                    src["next_run"] = now + src["interval"]
                    try:
                        result = src["poll_fn"]()
                        if asyncio.iscoroutine(result):
                            result = await result
                        events = result if isinstance(result, list) else ([result] if result else [])
                        for ev in events:
                            if not isinstance(ev, dict):
                                continue
                            ev = dict(ev)
                            ev.setdefault("source", src["name"])
                            ev.setdefault("type", src["name"])
                            ev.setdefault("ts", time.time())
                            eid = ev.get("id")
                            if eid:
                                if eid in self._seen_ids:
                                    continue
                                self._seen_ids.add(eid)
                                if len(self._seen_ids) > 2000:
                                    self._seen_ids = set(list(self._seen_ids)[-1000:])
                            self.publish(ev)
                    except Exception as e:
                        print(f"[TriggerBus] poll source '{src['name']}' note: {e}")
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"[TriggerBus] poll loop note: {e}")
            await asyncio.sleep(5)


# ── default sense pollers (thin adapters over existing services) ──────

def _poll_new_files() -> List[Dict[str, Any]]:
    """New files seen by the file watcher since the last poll."""
    from services.file_watcher import file_watcher

    events: List[Dict[str, Any]] = []
    try:
        for f in file_watcher.get_recent_files(hours=1) or []:
            path = f.get("path") or f.get("name") or "?"
            events.append({
                "id": f"file:{path}:{f.get('modified', '')}",
                "type": "file_created",
                "source": "file_watcher",
                "summary": f"New/changed file: {path}",
                "data": f,
            })
    except Exception as e:
        print(f"[TriggerBus] file poll note: {e}")
    return events


async def _poll_urgent_email() -> List[Dict[str, Any]]:
    """Urgent, not-yet-handled email."""
    from services.email_processor import email_processor

    events: List[Dict[str, Any]] = []
    try:
        for e in await email_processor.get_urgent_emails() or []:
            eid = e.get("id") or e.get("uid") or str(e.get("subject"))
            events.append({
                "id": f"email:{eid}",
                "type": "urgent_email",
                "source": "email_processor",
                "summary": f"Urgent email: {e.get('subject', '(no subject)')} — from {e.get('from', e.get('sender', '?'))}",
                "data": {k: e.get(k) for k in ("id", "subject", "from", "sender", "snippet", "body") if e.get(k)},
            })
    except Exception as e:
        print(f"[TriggerBus] email poll note: {e}")
    return events


async def _poll_notifications() -> List[Dict[str, Any]]:
    """New phone notifications (delta-tracked inside adb_tools)."""
    try:
        from tools.adb_tools import fetch_new_notifications
        new = await asyncio.to_thread(fetch_new_notifications)
    except Exception:
        return []
    events: List[Dict[str, Any]] = []
    for n in new or []:
        text = n if isinstance(n, str) else str(n)[:200]
        events.append({
            "type": "phone_notification",
            "source": "notification_relay",
            "summary": f"Phone notification: {text[:140]}",
            "data": {"text": text},
        })
    return events


def register_default_sources(bus: "TriggerBus") -> None:
    bus.register_poll_source("files", _poll_new_files, POLL_INTERVALS["files"])
    bus.register_poll_source("notifications", _poll_notifications, POLL_INTERVALS["notifications"])
    bus.register_poll_source("email", _poll_urgent_email, POLL_INTERVALS["email"])
    # Phase 2 — unified senses: calendar + smart home feed the same queue.
    # Phase 4/5 — habits + self-diagnosis join the same pipeline.
    # Phase 6 — proactive advisor suggestions join too.
    try:
        from services.perception_feed import (
            poll_calendar_upcoming, poll_smart_home_changes, poll_habit_check,
            poll_health_check, poll_advisor_suggestions,
        )
        bus.register_poll_source("calendar", poll_calendar_upcoming, POLL_INTERVALS["calendar"])
        bus.register_poll_source("smart_home", poll_smart_home_changes, POLL_INTERVALS["smart_home"])
        bus.register_poll_source("habits", poll_habit_check, POLL_INTERVALS["habits"])
        bus.register_poll_source("health", poll_health_check, POLL_INTERVALS["health"])
        bus.register_poll_source("advisor", poll_advisor_suggestions, POLL_INTERVALS["advisor"])
    except Exception as e:
        print(f"[TriggerBus] sense sources note: {e}")


# Global singleton
trigger_bus = TriggerBus()
