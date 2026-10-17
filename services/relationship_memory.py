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
        return "Person: " + "; ".join(bits)

    def all_people(self) -> List[Dict[str, Any]]:
        return sorted(self._people.values(),
                      key=lambda p: p.get("last_seen", ""), reverse=True)


# Global singleton
relationships = RelationshipMemory()
