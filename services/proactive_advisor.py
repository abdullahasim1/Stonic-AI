"""Proactive Advisor — background calendar/weather/traffic nudges."""
import asyncio
import time
from typing import Dict, Optional


class ProactiveAdvisor:
    """Wakes periodically: next meeting + weather → 'Boss, niklo ab' alerts."""

    def __init__(self):
        self._running = False
        self._task: Optional[asyncio.Task] = None
        self._last_alert = 0.0
        self._cooldown = 600  # 10 min between similar alerts
        self.ws_manager = None

    def bind_ws(self, manager):
        self.ws_manager = manager

    async def _broadcast(self, message: str, level: str = "info"):
        if self.ws_manager:
            try:
                await self.ws_manager.broadcast({
                    "type": "proactive_alert",
                    "agent": "STONIC",
                    "level": level,
                    "title": "Proactive Advisor",
                    "message": message,
                })
            except Exception:
                pass

    async def _build_meeting_alert(self) -> Optional[Dict]:
        """Pure builder: meeting-soon alert dict, or None. Broadcasts nothing."""
        now = time.time()
        if now - self._last_alert < self._cooldown:
            return None
        try:
            from services.calendar_engine import calendar_engine
            nxt = await calendar_engine.get_next_meeting()
        except Exception:
            nxt = None
        if not nxt:
            return None
        try:
            from datetime import datetime
            start = datetime.fromisoformat(nxt.get("start_time", ""))
            mins = (start - datetime.now()).total_seconds() / 60
        except Exception:
            return None
        if not (0 < mins <= 45):
            return None

        weather_note = ""
        try:
            from services.weather_traffic import weather_traffic
            w = await weather_traffic.get_weather()
            if isinstance(w, dict):
                weather_note = f" Weather: {w.get('temperature', w.get('temp', ''))} {w.get('condition', w.get('desc', ''))}".strip()
        except Exception:
            pass

        leave_in = max(1, int(mins - 10))
        msg = (
            f"Boss, '{nxt.get('title', 'meeting')}' in {int(mins)} min"
            f" ({nxt.get('location') or 'online'}).{weather_note} "
            f"Traffic ke hisaab se {leave_in} min pehle nikalna."
        )
        return {
            "message": msg,
            "meeting": nxt.get("title"),
            "minutes": int(mins),
            "start_time": nxt.get("start_time"),
            "location": nxt.get("location"),
        }

    async def build_suggestion(self) -> Optional[Dict]:
        """Phase 6: suggestion for the decision engine (no broadcast, no side effects).

        Returns an event-ready dict, or None. The decision engine decides what
        to do with it — the advisor suggests, the mind decides.
        """
        alert = await self._build_meeting_alert()
        if not alert:
            return None
        return {
            "id": f"advisor:{alert.get('meeting', '?')}:{alert.get('start_time', '?')}",
            "type": "advisor_suggestion",
            "source": "proactive_advisor",
            "summary": alert["message"][:160],
            # The advisor's own loop still broadcasts time-sensitive alerts
            # directly (tested UX); this event lets the mind add intelligence
            # around it (follow-ups, nudges) instead of double-notifying.
            "data": {**alert, "ui_path_active": True},
        }

    async def check_once(self) -> Optional[Dict]:
        """Single sweep — returns alert dict if one should fire."""
        alert = await self._build_meeting_alert()
        if not alert:
            return None
        self._last_alert = time.time()
        await self._broadcast(alert["message"], level="warning")
        return alert

    async def _loop(self):
        while self._running:
            try:
                await self.check_once()
            except Exception:
                pass
            await asyncio.sleep(120)

    async def start(self):
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._loop())

    def stop(self):
        self._running = False
        if self._task:
            self._task.cancel()
            self._task = None


proactive_advisor = ProactiveAdvisor()
