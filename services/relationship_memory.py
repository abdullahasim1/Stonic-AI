"""
Relationship memory — the humans in Abdullah's life.

Per-person profiles built from evidence (messages, calls, voice prints):
name, channels, preferences, do-not-disturb windows, rolling history.
Never hardcoded — the AI learns who people are from interacting with them.

person_id format: "<channel>:<remote_id>" (e.g. "whatsapp:+923001234567").
Identities can be linked when the same human appears on two channels.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

DATA_DIR = Path(__file__).parent.parent / "data"
STORE_PATH = DATA_DIR / "relationships.json"


class RelationshipMemory:
    """JSON-backed per-person profiles. Evidence in, assumptions never."""

    def __init__(self, store_path: Optional[Path] = None) -> None:
        self._store = store_path or STORE_PATH
        self._people: Dict[str, Dict[str, Any]] = {}
        self._load()

    # ── persistence ──
    def _load(self) -> None:
        try:
            if self._store.exists():
                self._people = json.loads(self._store.read_text()) or {}
        except Exception:
            self._people = {}

    def _save(self) -> None:
        try:
            self._store.parent.mkdir(parents=True, exist_ok=True)
            self._store.write_text(json.dumps(self._people, indent=2, ensure_ascii=False))
        except Exception:
            pass

    # ── core ──
    @staticmethod
    def person_id(channel: str, remote_id: str) -> str:
        return f"{(channel or 'unknown').strip().lower()}:{(remote_id or '').strip()}"

    def _blank(self, pid: str, name: str = "") -> Dict[str, Any]:
        return {
            "id": pid,
            "name": name or pid,
            "channels": {},
            "preferences": {},
            "dnd": None,  # {"start": "22:00", "end": "08:00"}
            "notes": [],
            "recent": [],  # last 5 interaction summaries
            "interaction_count": 0,
            "first_seen": datetime.now().isoformat(timespec="minutes"),
            "last_seen": datetime.now().isoformat(timespec="minutes"),
            # Phase 7 — theory of mind: probabilistic predictions about this
            # person's needs/state. Refreshed periodically; always labeled as
            # predictions, never treated as facts. DND rules stay absolute.
            "predictions": [],  # [{"prediction": str, "at": iso, "basis": str}]
            "predictions_updated": "",
        }

    def note_interaction(
        self,
        channel: str,
        remote_id: str,
        name: str = "",
        summary: str = "",
    ) -> Dict[str, Any]:
        """Record that this person interacted. Creates the profile from evidence."""
        pid = self.person_id(channel, remote_id)
        p = self._people.get(pid) or self._blank(pid, name)
        if name and (not p["name"] or p["name"] == pid or p["name"] == "Someone"):
            p["name"] = name[:80]
        p["channels"][channel] = remote_id
        p["interaction_count"] = int(p.get("interaction_count", 0)) + 1
        p["last_seen"] = datetime.now().isoformat(timespec="minutes")
        if summary:
            recent = p.get("recent") or []
            recent.append({"at": p["last_seen"], "summary": summary[:200]})
            p["recent"] = recent[-5:]
        self._people[pid] = p
        self._save()
        return p

    def get_person(self, person_id: str) -> Optional[Dict[str, Any]]:
        return self._people.get(person_id)

    def find_by_channel(self, channel: str, remote_id: str) -> Optional[Dict[str, Any]]:
        return self._people.get(self.person_id(channel, remote_id))

    def link(self, person_id: str, channel: str, remote_id: str) -> bool:
        """Merge another channel identity into an existing person."""
        p = self._people.get(person_id)
        if not p:
            return False
        p["channels"][channel] = remote_id
        other_pid = self.person_id(channel, remote_id)
        if other_pid != person_id and other_pid in self._people:
            other = self._people.pop(other_pid)
            p["interaction_count"] += int(other.get("interaction_count", 0))
            p["recent"] = (p.get("recent", []) + other.get("recent", []))[-5:]
        self._save()
        return True

    def set_preference(self, person_id: str, key: str, value: str) -> bool:
        p = self._people.get(person_id)
        if not p:
            return False
        p["preferences"][str(key)[:60]] = str(value)[:300]
        self._save()
        return True

    def add_note(self, person_id: str, note: str) -> bool:
        p = self._people.get(person_id)
        if not p:
            return False
        notes = p.get("notes") or []
        notes.append({"at": datetime.now().isoformat(timespec="minutes"), "note": note[:300]})
        p["notes"] = notes[-20:]
        self._save()
        return True

    # ── do-not-disturb ──
    def set_dnd(self, person_id: str, start: str, end: str) -> bool:
        """Set a daily quiet window, HH:MM 24h. Overnight wrap (22:00→08:00) supported."""
        p = self._people.get(person_id)
        if not p:
            return False
        try:
            for t in (start, end):
                datetime.strptime(t, "%H:%M")
        except ValueError:
            return False
        p["dnd"] = {"start": start, "end": end}
        self._save()
        return True

    def clear_dnd(self, person_id: str) -> bool:
        p = self._people.get(person_id)
        if not p:
            return False
        p["dnd"] = None
        self._save()
        return True

    def is_dnd(self, person_id: str, now: Optional[datetime] = None) -> bool:
        p = self._people.get(person_id) or {}
        dnd = p.get("dnd")
        if not dnd:
            return False
        try:
            now = now or datetime.now()
            cur = now.hour * 60 + now.minute
            s_h, s_m = map(int, dnd["start"].split(":"))
            e_h, e_m = map(int, dnd["end"].split(":"))
            start, end = s_h * 60 + s_m, e_h * 60 + e_m
            if start <= end:
                return start <= cur < end
            return cur >= start or cur < end  # overnight wrap
        except Exception:
            return False

    # ── for the decision engine ──
    def describe_for_context(self, person_id: str) -> str:
        """One compact block: who this is, what to know, DND state."""
        p = self._people.get(person_id)
        if not p:
            return ""
        bits = [f"{p.get('name', person_id)}"]
        if self.is_dnd(person_id):
            dnd = p["dnd"]
            bits.append(f"DO-NOT-DISTURB until {dnd['end']} — do not message/call now")
        prefs = p.get("preferences") or {}
        if prefs:
            bits.append("likes: " + "; ".join(f"{k}={v}" for k, v in list(prefs.items())[:4]))
        recent = p.get("recent") or []
        if recent:
            bits.append("recent: " + " | ".join(r.get("summary", "")[:80] for r in recent[-2:]))
        notes = p.get("notes") or []
        if notes:
            bits.append("note: " + notes[-1].get("note", "")[:120])
        # Phase 7 — theory of mind: probabilistic predictions, labeled as such.
        # These inform care; DND above remains absolute.
        preds = p.get("predictions") or []
        if preds:
            ptxt = "; ".join(x.get("prediction", "")[:110] for x in preds[:3] if x.get("prediction"))
            if ptxt:
                bits.append(f"predicted needs (probabilistic, not certain): {ptxt}")
        return "Person: " + "; ".join(bits)

    async def refresh_predictions(self, force: bool = False, max_age_hours: float = 12) -> Dict[str, Any]:
        """Refresh theory-of-mind predictions for known people.

        One LLM pass over all people with recent activity: predicts likely
        needs/states from evidence (upcoming events, interaction recency and
        tone, notes). Predictions are stored labeled as probabilistic and
        surface in describe_for_context so the decision engine and the
        proactive advisor can act on them with appropriate humility.
        Skipped when predictions are fresh unless force=True.
        """
        from datetime import datetime as _dt, timedelta as _td
        people = [p for p in self._people.values() if int(p.get("interaction_count", 0)) >= 2]
        if not people:
            return {"status": "no_people", "refreshed": 0}
        now = _dt.now()
        if not force:
            people = [
                p for p in people
                if not p.get("predictions_updated")
                or (now - _dt.fromisoformat(p["predictions_updated"])) > _td(hours=max_age_hours)
            ]
            if not people:
                return {"status": "fresh", "refreshed": 0}

        # Upcoming events as shared context (titles only, no bodies).
        upcoming_txt = ""
        try:
            from services.calendar_engine import calendar_engine
            import asyncio as _aio
            evs = await _aio.wait_for(calendar_engine.get_events(days=2), timeout=15) or []
            bits = []
            for e in evs[:8]:
                bits.append(f"{e.get('title', '(untitled)')} @ {e.get('start_time', '?')}")
            if bits:
                upcoming_txt = "Upcoming: " + " | ".join(bits)
        except Exception:
            pass

        cards = []
        for p in people[:12]:
            recent = " | ".join(r.get("summary", "")[:90] for r in (p.get("recent") or [])[-3:])
            cards.append(
                f"- id={p['id']} name={p.get('name')} "
                f"(interactions={p.get('interaction_count')}, last_seen={p.get('last_seen')}) "
                f"recent=[{recent}] notes={[n.get('note', '')[:90] for n in (p.get('notes') or [])[-2:]]}"
            )
        prompt = (
            "You are modeling what people in a human's life likely need — theory of mind. "
            "For each person below, predict 1-2 likely near-term needs or states from the "
            "evidence ONLY. Good predictions are concrete and time-aware "
            "('likely wants a briefing before the 3pm meeting', 'messaged late — keep it short'). "
            "Do not invent facts. Mark each with its basis.\n\n"
            + "\n".join(cards)
            + (f"\n{upcoming_txt}\n" if upcoming_txt else "\n")
            + '\nRespond with JSON only: {"predictions": {"<person_id>": '
              '[{"prediction": "...", "basis": "..."}]}}'
        )
        refreshed = 0
        try:
            from services.llm_gateway import llm_gateway
            import json as _json
            raw = await llm_gateway.generate_content(prompt, temperature=0.4)
            if raw:
                start, end = raw.find("{"), raw.rfind("}")
                if start != -1 and end > start:
                    data = _json.loads(raw[start:end + 1])
                    pmap = data.get("predictions") or {}
                    for pid, items in pmap.items():
                        p = self._people.get(pid)
                        if not p or not isinstance(items, list):
                            continue
                        clean = []
                        for it in items[:3]:
                            if isinstance(it, dict) and it.get("prediction"):
                                clean.append({
                                    "prediction": str(it["prediction"])[:160],
                                    "basis": str(it.get("basis", ""))[:160],
                                    "at": now.isoformat(timespec="minutes"),
                                })
                        p["predictions"] = clean
                        p["predictions_updated"] = now.isoformat(timespec="minutes")
                        refreshed += 1
            if refreshed:
                self._save()
        except Exception as e:
            print(f"[RelationshipMemory] prediction refresh note: {e}")
        return {"status": "ok", "refreshed": refreshed}

    def all_people(self) -> List[Dict[str, Any]]:
        return sorted(self._people.values(),
                      key=lambda p: p.get("last_seen", ""), reverse=True)


# Global singleton
relationships = RelationshipMemory()
