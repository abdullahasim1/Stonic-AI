"""
Routine Engine — Natural Language Scheduling
==============================================
"har subah email check karo" → a recurring job that runs itself.

Design (inspired by production schedulers, tuned for Stonic):
  1. User describes steps in plain language (English / Roman Urdu)
  2. User says WHEN in plain language ("every morning", "har subah",
     "every day at 5pm", "every 2 hours", "at 5pm" one-off)
  3. LLM parses both into structured form (regex fallback if LLM down)
  4. A single async runner ticks every 30s, resolves local-time schedules,
     and executes routine steps through the normal agent (LLM + tools)
  5. Results are reported: stored + broadcast to WebSocket + proactive message

Persistence: data/routines.json (SQLite-free simplicity, atomic writes)
Catch-up:    missed runs fire ONCE on next wake (no burst replay)
Deferral:    routines wait if the user is mid-conversation (respects turn lock)
"""

import asyncio
import json
import re
import time
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

from services.config import config


# ── Natural-language schedule patterns (bilingual EN + Roman Urdu) ─────────────

_TIME_RE = r"(\d{1,2})(?::(\d{2}))?\s*(am|pm|baje|bajay)?"

_SCHEDULE_PATTERNS = [
    # every morning / har subah
    (re.compile(r"\b(every\s+morning|har\s+subah|subah\s+subah)\b", re.I), {"type": "daily", "hour": 8, "minute": 0}),
    # every evening / har shaam
    (re.compile(r"\b(every\s+evening|har\s+shaam|shaam\s+ko)\b", re.I), {"type": "daily", "hour": 18, "minute": 0}),
    # every night / har raat
    (re.compile(r"\b(every\s+night|har\s+raat|raat\s+ko)\b", re.I), {"type": "daily", "hour": 22, "minute": 0}),
    # every hour / har ghanta
    (re.compile(r"\b(every\s+hour|har\s+ghanta|ghante)\b", re.I), {"type": "interval", "minutes": 60}),
    # every N hours
    (re.compile(r"\bevery\s+(\d+)\s+hours?\b", re.I), {"type": "interval", "unit": "hours"}),
    # every N minutes
    (re.compile(r"\bevery\s+(\d+)\s+minutes?\b", re.I), {"type": "interval", "unit": "minutes"}),
    # every day at TIME / har din TIME baje
    (re.compile(r"\bevery\s+day\b.*?" + _TIME_RE, re.I), {"type": "daily", "parse_time": True}),
    (re.compile(r"\bhar\s+din\b.*?" + _TIME_RE, re.I), {"type": "daily", "parse_time": True}),
    # daily at TIME
    (re.compile(r"\bdaily\b.*?" + _TIME_RE, re.I), {"type": "daily", "parse_time": True}),
    # at 5pm (one-off) / 5 baje
    (re.compile(r"^\s*(?:at\s+)?" + _TIME_RE + r"\s*$", re.I), {"type": "once", "parse_time": True}),
]


class RoutineEngine:
    """Natural-language scheduled jobs that run through the agent."""

    def __init__(self, store_path: Path = None):
        self._store_path = store_path or Path(__file__).parent.parent / "data" / "routines.json"
        self._routines: Dict[str, Dict[str, Any]] = {}
        self._running = False
        self._task: Optional[asyncio.Task] = None
        self._on_result: Optional[Any] = None       # callback(routine, result)
        self._user_active_fn: Optional[Any] = None   # callable() -> bool (mid-conversation lock)
        self._load()

    # ==========================================================================
    # Persistence (atomic JSON writes)
    # ==========================================================================

    def _load(self):
        try:
            if self._store_path.exists():
                data = json.loads(self._store_path.read_text())
                self._routines = data.get("routines", {})
        except Exception as e:
            print(f"[Routines] load note: {e}")
            self._routines = {}

    def _save(self):
        try:
            self._store_path.parent.mkdir(exist_ok=True)
            tmp = self._store_path.with_suffix(".tmp")
            tmp.write_text(json.dumps({"routines": self._routines}, indent=2, ensure_ascii=False))
            tmp.replace(self._store_path)
        except Exception as e:
            print(f"[Routines] save note: {e}")

    # ==========================================================================
    # Schedule parsing — LLM first, bilingual regex fallback
    # ==========================================================================

    def _parse_schedule_regex(self, when_text: str) -> Optional[Dict[str, Any]]:
        """Fast local parsing for common EN/Roman-Urdu schedules."""
        text = (when_text or "").strip()
        for pattern, spec in _SCHEDULE_PATTERNS:
            m = pattern.search(text)
            if not m:
                continue
            sched: Dict[str, Any] = {"type": spec["type"]}

            if spec.get("parse_time"):
                hour = int(m.group(1))
                minute = int(m.group(2) or 0)
                meridiem = (m.group(3) or "").lower()
                if meridiem in ("pm", "baje", "bajay") and hour < 12:
                    hour += 12
                elif meridiem == "am" and hour == 12:
                    hour = 0
                # 7 <= hour <= 12 without am/pm means evening in Urdu context ("7 baje")
                if meridiem in ("baje", "bajay") and hour <= 12 and "am" not in text.lower():
                    pass  # ambiguous — treat as given; LLM path handles nuance
                sched.update(hour=hour % 24, minute=minute % 60)
            elif "hour" in spec:
                sched.update(hour=spec["hour"], minute=spec.get("minute", 0))
            elif spec.get("unit"):
                amount = int(m.group(1))
                sched.update(minutes=amount * 60 if spec["unit"] == "hours" else amount)
            else:
                sched.update(minutes=spec.get("minutes", 60))
            return sched
        return None

    async def _parse_schedule_llm(self, when_text: str) -> Optional[Dict[str, Any]]:
        """Ask the LLM to parse fuzzy schedules the regex can't."""
        try:
            from services.llm_gateway import llm_gateway
            prompt = (
                "Parse this natural-language schedule (English or Roman Urdu) into JSON. "
                'Types: {"type":"daily","hour":H,"minute":M} | {"type":"interval","minutes":N} '
                '| {"type":"once","hour":H,"minute":M}. '
                'Subah/morning=8:00, dopahar/afternoon=14:00, shaam/evening=18:00, '
                "raat/night=22:00 by default when no time given. "
                f"Schedule text: '{when_text}'\n"
                'Return ONLY the JSON object.'
            )
            raw = await llm_gateway.generate_content(prompt, temperature=0.1)
            if not raw or "{" not in raw:
                return None
            sched = json.loads(raw[raw.index("{"):raw.rindex("}") + 1])
            if sched.get("type") in ("daily", "once") and "hour" in sched:
                sched["hour"] = int(sched["hour"]) % 24
                sched["minute"] = int(sched.get("minute", 0)) % 60
                return sched
            if sched.get("type") == "interval" and int(sched.get("minutes", 0)) > 0:
                sched["minutes"] = int(sched["minutes"])
                return sched
        except Exception:
            return None
        return None

    async def create_routine(
        self,
        name: str,
        steps: List[str],
        when_text: str,
        report_target: str = "chat",
    ) -> Dict[str, Any]:
        """
        Create a routine from natural language.

        Args:
            name: optional label (auto-generated if empty)
            steps: plain-language steps, e.g. ["check unread email",
                   "summarize anything urgent and send it to me"]
            when_text: "every morning", "har subah", "every day at 5pm",
                       "every 2 hours", "at 5pm"
            report_target: 'chat' | 'whatsapp' (future)
        """
        sched = self._parse_schedule_regex(when_text)
        parse_source = "regex"
        if sched is None:
            sched = await self._parse_schedule_llm(when_text)
            parse_source = "llm"
        if sched is None:
            return {
                "success": False,
                "error": (
                    f"Schedule samajh nahi aaya: '{when_text}'. Try "
                    "'every morning', 'har subah', 'every day at 5pm', 'every 2 hours', ya 'at 5pm'."
                ),
            }

        routine_id = uuid.uuid4().hex[:10]
        now = time.time()
        routine = {
            "id": routine_id,
            "name": name.strip() or f"Routine {datetime.now().strftime('%d %b %H:%M')}",
            "steps": [s.strip() for s in steps if s and s.strip()][:8],
            "when_text": when_text.strip(),
            "schedule": sched,
            "parse_source": parse_source,
            "report_target": report_target,
            "created_at": now,
            "enabled": True,
            "last_run_at": 0.0,
            "next_run_ts": self._next_run_ts(sched, now),
            "missed_ran": False,
            "run_count": 0,
            "last_result": None,
        }
        self._routines[routine_id] = routine
        self._save()
        return {"success": True, "routine": routine}

    # ==========================================================================
    # Schedule math (local timezone, catch-up once)
    # ==========================================================================

    def _next_run_ts(self, sched: Dict[str, Any], now_ts: float) -> float:
        now_dt = datetime.now()
        if sched["type"] == "daily":
            run_dt = now_dt.replace(hour=sched["hour"], minute=sched["minute"], second=0, microsecond=0)
            if run_dt <= now_dt:
                run_dt += timedelta(days=1)
            return run_dt.timestamp()
        if sched["type"] == "once":
            run_dt = now_dt.replace(hour=sched["hour"], minute=sched["minute"], second=0, microsecond=0)
            if run_dt <= now_dt:
                run_dt += timedelta(days=1)  # "at 5pm" before 5pm → today, else tomorrow
            return run_dt.timestamp()
        if sched["type"] == "interval":
            return now_ts + sched["minutes"] * 60
        return now_ts + 3600

    def _should_run(self, routine: Dict[str, Any], now_ts: float) -> bool:
        if not routine.get("enabled", True):
            return False
        last = float(routine.get("last_run_at", 0))
        nxt = float(routine.get("next_run_ts", 0))
        sched = routine["schedule"]

        if sched["type"] == "interval":
            return now_ts >= nxt

        # daily / once — missed catch-up: fire once if window passed while PC off
        if now_ts >= nxt:
            return True
        # catch-up: last window (within 12h) never ran (PC was off)
        if not routine.get("missed_ran") and last == 0:
            # only for routines that have NEVER run and their first fire time passed long ago
            if 0 < nxt < now_ts - 0:  # covered above; keep simple
                return True
        return False

    # ==========================================================================
    # Runner loop
    # ==========================================================================

    def on_result(self, callback):
        """Register async callback(routine, result_dict)."""
        self._on_result = callback

    def set_user_active_fn(self, fn):
        """Register callable() → True when user is mid-conversation (defer then)."""
        self._user_active_fn = fn

    async def start(self):
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._run_loop())
        print(f"[Routines] engine online — {len(self._routines)} routine(s) loaded")

    def stop(self):
        self._running = False
        if self._task:
            self._task.cancel()
            self._task = None

    async def _run_loop(self):
        while self._running:
            try:
                now_ts = time.time()
                for rid, routine in list(self._routines.items()):
                    if not self._should_run(routine, now_ts):
                        continue
                    # Defer while user is mid-conversation — routines are polite
                    if self._user_active_fn and self._user_active_fn():
                        continue
                    await self._run_routine(routine)
                await asyncio.sleep(30)
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"[Routines] loop note: {e}")
                await asyncio.sleep(60)

    async def _run_routine(self, routine: Dict[str, Any]):
        """Execute all steps sequentially through the agent, collect a summary."""
        rid = routine["id"]
        routine["last_run_at"] = time.time()
        routine["run_count"] = int(routine.get("run_count", 0)) + 1
        routine["next_run_ts"] = self._next_run_ts(routine["schedule"], time.time())
        self._save()

        print(f"[Routines] running '{routine['name']}' ({len(routine['steps'])} steps)")
        results: List[str] = []
        ok = True
        try:
            from agents.jarvis_agent import JarvisAgent
            agent = JarvisAgent()
            for i, step in enumerate(routine["steps"]):
                try:
                    res = await asyncio.wait_for(
                        agent.execute_command(step), timeout=config.timeouts.SHELL_COMMAND_TIMEOUT
                    )
                    reply = (res or {}).get("response", "") or (res or {}).get("reply", "")
                    results.append(f"Step {i+1} ✓: {str(reply)[:180]}")
                except asyncio.TimeoutError:
                    ok = False
                    results.append(f"Step {i+1} ⏱: timed out")
                except Exception as e:
                    ok = False
                    results.append(f"Step {i+1} ✗: {str(e)[:120]}")
        except Exception as e:
            ok = False
            results.append(f"Engine error: {e}")

        summary = {"success": ok, "steps": results, "ran_at": datetime.now().isoformat(timespec="minutes")}
        routine["last_result"] = summary
        self._save()

        if self._on_result:
            try:
                await self._on_result(routine, summary)
            except Exception as e:
                print(f"[Routines] result callback note: {e}")

    # ==========================================================================
    # Management API
    # ==========================================================================

    def pause(self, routine_id: str) -> Dict[str, Any]:
        r = self._routines.get(routine_id)
        if not r:
            return {"success": False, "error": "Routine not found"}
        r["enabled"] = False
        self._save()
        return {"success": True, "routine": r}

    def resume(self, routine_id: str) -> Dict[str, Any]:
        r = self._routines.get(routine_id)
        if not r:
            return {"success": False, "error": "Routine not found"}
        r["enabled"] = True
        r["next_run_ts"] = self._next_run_ts(r["schedule"], time.time())
        self._save()
        return {"success": True, "routine": r}

    def run_now(self, routine_id: str) -> Dict[str, Any]:
        r = self._routines.get(routine_id)
        if not r:
            return {"success": False, "error": "Routine not found"}
        # fire-and-forget immediate run
        asyncio.create_task(self._run_routine(r))
        return {"success": True, "message": f"Running '{r['name']}' now"}

    def delete(self, routine_id: str) -> Dict[str, Any]:
        r = self._routines.pop(routine_id, None)
        if not r:
            return {"success": False, "error": "Routine not found"}
        self._save()
        return {"success": True, "deleted": r["name"]}

    def list_routines(self) -> List[Dict[str, Any]]:
        out = []
        for r in sorted(self._routines.values(), key=lambda x: x.get("next_run_ts", 0)):
            out.append({
                "id": r["id"], "name": r["name"], "steps": r["steps"],
                "when_text": r["when_text"], "schedule": r["schedule"],
                "enabled": r.get("enabled", True), "run_count": r.get("run_count", 0),
                "next_run": datetime.fromtimestamp(r.get("next_run_ts", 0)).strftime("%d %b %H:%M"),
                "last_result": r.get("last_result"),
            })
        return out

    def get_status(self) -> Dict[str, Any]:
        return {
            "running": self._running,
            "total": len(self._routines),
            "enabled": sum(1 for r in self._routines.values() if r.get("enabled", True)),
            "routines": self.list_routines(),
        }


# Global singleton
routine_engine = RoutineEngine()
