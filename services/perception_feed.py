"""
Perception Feed — one unified snapshot of everything the AI can sense.

Senses inform; they never nag. This module:
  - builds a compact text snapshot for the decision engine's context, and
  - provides thin poll adapters so new sense events reach the trigger bus.

It decides nothing. The decision engine decides.
"""

import asyncio
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

# Snapshot cache: senses don't change second-to-second for decision purposes,
# and some sources (calendar API) are slow. Refresh at most once a minute.
_SNAPSHOT_TTL_S = 60
_snapshot_cache: Dict[str, Any] = {"ts": 0.0, "text": ""}

# Smart-home state diff memory (module-level; survives across polls)
_last_device_states: Dict[str, str] = {}


def _parse_start(event: Dict[str, Any]) -> Optional[datetime]:
    raw = event.get("start_time") or ""
    if not raw:
        return None
    try:
        # Handles both "2026-10-18T14:30:00" and "2026-10-18" (all-day)
        return datetime.fromisoformat(str(raw).replace("Z", "+00:00")).replace(tzinfo=None)
    except Exception:
        return None


async def get_snapshot() -> str:
    """Compact, cheap text block: what the senses report right now (cached 60s)."""
    now = time.time()
    if now - _snapshot_cache["ts"] < _SNAPSHOT_TTL_S:
        return _snapshot_cache["text"]

    parts: List[str] = []

    # Eyes: what is on screen right now
    try:
        from services.screen_capture import ScreenCaptureService
        title = ScreenCaptureService().get_active_window_title() or ""
        if title.strip():
            parts.append(f"Active window: {title.strip()[:80]}")
    except Exception:
        pass

    # Ears: is the mic listener running
    try:
        from services.voice_input import VoiceInput
        st = VoiceInput().get_mic_status() or {}
        if st.get("listening"):
            parts.append("Microphone: voice listener active")
    except Exception:
        pass

    # Calendar: what's coming up in the next 24h (best effort, 8s cap)
    try:
        from services.calendar_engine import calendar_engine
        events = await asyncio.wait_for(calendar_engine.get_events(days=1), timeout=8)
        upcoming = [e for e in (events or []) if _parse_start(e) and _parse_start(e) > datetime.now()]
        upcoming = sorted(upcoming, key=_parse_start)[:3]
        if upcoming:
            txt = "; ".join(
                f"{e.get('title', '(untitled)')} at {_parse_start(e).strftime('%H:%M')}"
                for e in upcoming
            )
            parts.append(f"Coming up (24h): {txt}")
    except Exception:
        pass

    # Smart home: only if devices are configured
    try:
        from services.smart_home import SmartHome
        devices = await asyncio.wait_for(SmartHome().get_devices(), timeout=8) or []
        if devices:
            on = [d for d in devices if str(d.get("state", "")).lower() in ("on", "open", "active", "true")]
            parts.append(f"Smart home: {len(devices)} devices, {len(on)} active")
    except Exception:
        pass

    # Phone notifications: just the latest few
    try:
        from services.notification_relay import NotificationRelay
        hist = NotificationRelay().get_history(limit=3) or []
        if hist:
            txt = "; ".join(
                f"{h.get('app', '?')}: {(h.get('text') or h.get('title') or '')[:60]}"
                for h in hist
            )
            parts.append(f"Recent notifications: {txt}")
    except Exception:
        pass

    text = "\n".join(parts)
    _snapshot_cache["ts"] = now
    _snapshot_cache["text"] = text
    return text


# ── poll adapters (thin; registered on the trigger bus) ───────────────

async def poll_calendar_upcoming() -> List[Dict[str, Any]]:
    """Calendar events starting within the next 30 minutes."""
    try:
        from services.calendar_engine import calendar_engine
        events = await asyncio.wait_for(calendar_engine.get_events(days=1), timeout=15) or []
        now = datetime.now()
        out = []
        for e in events:
            start = _parse_start(e)
            if not start:
                continue
            mins = (start - now).total_seconds() / 60
            if 0 < mins <= 30:
                eid = e.get("id") or e.get("title", "")
                out.append({
                    "id": f"cal:{eid}:{start.strftime('%Y%m%d%H%M')}",
                    "type": "calendar_upcoming",
                    "source": "calendar",
                    "summary": f"Starting in {int(mins)} min: {e.get('title', '(untitled)')}",
                    "data": {"title": e.get("title"), "start_time": e.get("start_time"),
                             "location": e.get("location"), "minutes": int(mins)},
                })
        return out
    except Exception:
        return []


async def poll_smart_home_changes() -> List[Dict[str, Any]]:
    """Emit an event when a smart-home device changes state."""
    global _last_device_states
    try:
        from services.smart_home import SmartHome
        devices = await asyncio.wait_for(SmartHome().get_devices(), timeout=15) or []
        if not devices:
            return []
        out = []
        current: Dict[str, str] = {}
        for d in devices:
            did = str(d.get("id") or d.get("name") or "?")
            state = str(d.get("state", ""))
            current[did] = state
            prev = _last_device_states.get(did)
            if prev is not None and prev != state:
                out.append({
                    "id": f"smarthome:{did}:{state}:{int(time.time() // 60)}",
                    "type": "smart_home_change",
                    "source": "smart_home",
                    "summary": f"Smart home: {d.get('name', did)} changed {prev} → {state}",
                    "data": {"device": did, "from": prev, "to": state},
                })
        _last_device_states = current
        return out
    except Exception:
        return []


async def poll_habit_check() -> List[Dict[str, Any]]:
    """Phase 4: one quiet digest of habits due today (never one event per habit)."""
    try:
        from services.habit_builder import HabitBuilder
        habits = HabitBuilder().list_habits() or []
        today = datetime.now().strftime("%Y-%m-%d")
        pending = []
        for h in habits:
            if h.get("frequency", "daily") != "daily":
                continue
            if today in (h.get("completions") or []):
                continue
            pending.append(f"{h.get('name', '?')} (streak {h.get('current_streak', 0)})")
        if not pending:
            return []
        return [{
            "id": f"habits:{today}",
            "type": "habit_check",
            "source": "habit_builder",
            "summary": f"Habits not yet done today: {'; '.join(pending[:5])}",
            "data": {"pending": pending[:10], "date": today},
        }]
    except Exception:
        return []


async def poll_health_check() -> List[Dict[str, Any]]:
    """Phase 5: daily self-diagnosis. Emits an event ONLY if something needs attention."""
    try:
        from services.self_diagnosis import SelfDiagnosis
        diag = SelfDiagnosis()
        report = await asyncio.wait_for(diag.run_full_check(), timeout=120)
        alerts = [a for a in (report.get("alerts") or []) if not a.get("resolved")]
        if not alerts:
            return []
        top = "; ".join(
            f"[{a.get('severity', '?')}] {a.get('component', '?')}: {a.get('message', '')[:100]}"
            for a in alerts[:5]
        )
        return [{
            "id": f"health:{datetime.now().strftime('%Y-%m-%d')}",
            "type": "health_report",
            "source": "self_diagnosis",
            "summary": f"Self-diagnosis found {len(alerts)} open issue(s): {top}",
            "data": {"alert_count": len(alerts), "alerts": alerts[:5]},
        }]
    except Exception:
        return []


async def poll_advisor_suggestions() -> List[Dict[str, Any]]:
    """Phase 6: proactive advisor suggestions → the decision engine.

    The advisor's own loop still handles time-sensitive UI broadcasts; this
    lets the mind add intelligence (follow-ups, cross-channel nudges).
    """
    try:
        from services.proactive_advisor import proactive_advisor
        suggestion = await asyncio.wait_for(proactive_advisor.build_suggestion(), timeout=30)
        return [suggestion] if suggestion else []
    except Exception:
        return []
