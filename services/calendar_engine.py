"""
Calendar Engine — Calendar intelligence with Google Calendar API

Manages events, generates meeting notes, and finds free slots.
Uses Google Calendar API when available, falls back to local JSON store.
"""

import os
import json
import uuid
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional
from dataclasses import dataclass, field

from services.config import config, DATA_DIR


@dataclass
class CalendarEvent:
    id: str = ""
    title: str = ""
    description: str = ""
    start_time: str = ""
    end_time: str = ""
    location: str = ""
    attendees: list[str] = field(default_factory=list)
    status: str = "confirmed"
    reminder_minutes: int = 15
    notes_generated: str = ""


class CalendarEngine:
    """Calendar intelligence with Google Calendar API and local fallback."""

    def __init__(self):
        self._store_path = DATA_DIR / "calendar.json"
        self._events: dict[str, dict] = {}
        self._calendar_service = None
        self._load_store()
        self._init_google_calendar()

    def _load_store(self):
        try:
            if self._store_path.exists():
                with open(self._store_path) as f:
                    self._events = json.load(f)
        except Exception:
            self._events = {}

    def _save_store(self):
        try:
            DATA_DIR.mkdir(exist_ok=True)
            with open(self._store_path, "w") as f:
                json.dump(self._events, f, indent=2, default=str)
        except Exception:
            pass

    def _init_google_calendar(self):
        """Initialize Google Calendar API if credentials exist."""
        try:
            creds_file = config.api_keys.GMAIL_CREDENTIALS_FILE
            token_file = config.api_keys.GMAIL_TOKEN_FILE
            if not Path(creds_file).exists():
                return

            from google.oauth2.credentials import Credentials
            from google_auth_oauthlib.flow import InstalledAppFlow
            from google.auth.transport.requests import Request
            from googleapiclient.discovery import build

            SCOPES = ["https://www.googleapis.com/auth/calendar"]
            creds = None
            if Path(token_file).exists():
                creds = Credentials.from_authorized_user_file(token_file, SCOPES)

            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                else:
                    if not Path(creds_file).exists():
                        return
                    flow = InstalledAppFlow.from_client_secrets_file(creds_file, SCOPES)
                    creds = flow.run_local_server(port=0)
                with open(token_file, "w") as token:
                    token.write(creds.to_json())

            self._calendar_service = build("calendar", "v3", credentials=creds)
        except Exception:
            self._calendar_service = None

    async def get_events(self, days: int = 7) -> list[dict]:
        """Get upcoming events for the next N days."""
        if self._calendar_service:
            try:
                now = datetime.utcnow()
                time_min = now.isoformat() + "Z"
                time_max = (now + timedelta(days=days)).isoformat() + "Z"
                result = (
                    self._calendar_service.events()
                    .list(
                        calendarId="primary",
                        timeMin=time_min,
                        timeMax=time_max,
                        maxResults=100,
                        singleEvents=True,
                        orderBy="startTime",
                    )
                    .execute()
                )
                events = []
                for item in result.get("items", []):
                    event = {
                        "id": item.get("id", ""),
                        "title": item.get("summary", ""),
                        "description": item.get("description", ""),
                        "start_time": item.get("start", {}).get("dateTime", item.get("start", {}).get("date", "")),
                        "end_time": item.get("end", {}).get("dateTime", item.get("end", {}).get("date", "")),
                        "location": item.get("location", ""),
                        "attendees": [
                            a.get("email", "") for a in item.get("attendees", [])
                        ],
                        "status": item.get("status", "confirmed"),
                        "reminder_minutes": 15,
                        "notes_generated": "",
                    }
                    events.append(event)
                return events
            except Exception:
                pass

        # Fallback: local store
        now = datetime.now()
        cutoff = now + timedelta(days=days)
        events = []
        for e in self._events.values():
            try:
                start = datetime.fromisoformat(e.get("start_time", ""))
                if now <= start <= cutoff:
                    events.append(e)
            except Exception:
                continue
        events.sort(key=lambda x: x.get("start_time", ""))
        return events

    async def create_event(
        self,
        title: str,
        start: str,
        end: str,
        description: str = "",
        attendees: Optional[list[str]] = None,
    ) -> dict:
        """Create a calendar event."""
        event_id = str(uuid.uuid4())[:12]
        event_data = {
            "id": event_id,
            "title": title,
            "description": description,
            "start_time": start,
            "end_time": end,
            "location": "",
            "attendees": attendees or [],
            "status": "confirmed",
            "reminder_minutes": 15,
            "notes_generated": "",
        }

        if self._calendar_service:
            try:
                body = {
                    "summary": title,
                    "description": description,
                    "start": {"dateTime": start},
                    "end": {"dateTime": end},
                    "attendees": [{"email": a} for a in (attendees or [])],
                }
                result = (
                    self._calendar_service.events()
                    .insert(calendarId="primary", body=body)
                    .execute()
                )
                event_data["id"] = result.get("id", event_id)
            except Exception:
                pass

        self._events[event_data["id"]] = event_data
        self._save_store()
        return event_data

    async def get_today_events(self) -> list[dict]:
        """Get today's schedule."""
        now = datetime.now()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        today_end = today_start + timedelta(days=1)

        events = []
        for e in self._events.values():
            try:
                start = datetime.fromisoformat(e.get("start_time", ""))
                if today_start <= start < today_end:
                    events.append(e)
            except Exception:
                continue
        events.sort(key=lambda x: x.get("start_time", ""))
        return events

    async def get_next_meeting(self) -> Optional[dict]:
        """Get the next upcoming meeting."""
        now = datetime.now()
        upcoming = []
        for e in self._events.values():
            try:
                start = datetime.fromisoformat(e.get("start_time", ""))
                if start > now:
                    upcoming.append(e)
            except Exception:
                continue
        upcoming.sort(key=lambda x: x.get("start_time", ""))
        return upcoming[0] if upcoming else None

    async def generate_meeting_notes(self, event_id: str) -> str:
        """Generate meeting prep notes via LLM."""
        event = self._events.get(event_id)
        if not event:
            return ""

        try:
            from services.llm_gateway import llm_gateway
            prompt = (
                f"Generate concise meeting prep notes for:\n"
                f"Title: {event['title']}\n"
                f"Description: {event.get('description', 'None')}\n"
                f"Attendees: {', '.join(event.get('attendees', [])) or 'None'}\n"
                f"Include: agenda items, talking points, and action items."
            )
            notes = await llm_gateway.generate(prompt, temperature=0.5)
            if notes:
                self._events[event_id]["notes_generated"] = notes
                self._save_store()
                return notes
        except Exception:
            pass
        return ""

    async def get_free_slots(self, days: int = 7) -> list[dict]:
        """Find available time slots."""
        now = datetime.now()
        slots = []
        for day_offset in range(days):
            day = now + timedelta(days=day_offset)
            if day.weekday() >= 5:
                continue
            current = day.replace(hour=9, minute=0, second=0, microsecond=0)
            day_end = day.replace(hour=17, minute=0, second=0, microsecond=0)

            occupied = []
            for e in self._events.values():
                try:
                    e_start = datetime.fromisoformat(e.get("start_time", ""))
                    e_end = datetime.fromisoformat(e.get("end_time", ""))
                    if e_start.date() == day.date():
                        occupied.append((e_start, e_end))
                except Exception:
                    continue
            occupied.sort()

            for occ_start, occ_end in occupied:
                if occ_start > current:
                    slot_end = min(occ_start, day_end)
                    if (slot_end - current).total_seconds() >= 1800:
                        slots.append({
                            "date": day.strftime("%Y-%m-%d"),
                            "start": current.strftime("%H:%M"),
                            "end": slot_end.strftime("%H:%M"),
                        })
                current = max(current, occ_end)

            if current < day_end and (day_end - current).total_seconds() >= 1800:
                slots.append({
                    "date": day.strftime("%Y-%m-%d"),
                    "start": current.strftime("%H:%M"),
                    "end": day_end.strftime("%H:%M"),
                })

        return slots

    async def suggest_meeting_time(
        self, attendees: list[str], duration_minutes: int = 30
    ) -> Optional[dict]:
        """Find a common free slot for attendees."""
        slots = await self.get_free_slots(days=14)
        for slot in slots:
            slot_start = datetime.fromisoformat(f"{slot['date']}T{slot['start']}")
            slot_end = datetime.fromisoformat(f"{slot['date']}T{slot['end']}")
            slot_duration = (slot_end - slot_start).total_seconds() / 60
            if slot_duration >= duration_minutes:
                return {
                    "date": slot["date"],
                    "start": slot["start"],
                    "end": (slot_start + timedelta(minutes=duration_minutes)).strftime("%H:%M"),
                    "duration_minutes": duration_minutes,
                }
        return None

    async def get_weekly_summary(self) -> dict:
        """Summarize this week's events."""
        now = datetime.now()
        week_start = now - timedelta(days=now.weekday())
        week_end = week_start + timedelta(days=7)

        past = []
        upcoming = []
        for e in self._events.values():
            try:
                start = datetime.fromisoformat(e.get("start_time", ""))
                if week_start <= start < now:
                    past.append(e)
                elif now <= start < week_end:
                    upcoming.append(e)
            except Exception:
                continue

        return {
            "week_start": week_start.strftime("%Y-%m-%d"),
            "events_completed": len(past),
            "events_upcoming": len(upcoming),
            "past_events": past,
            "upcoming_events": upcoming,
        }

    def get_event(self, event_id: str) -> Optional[dict]:
        """Get event by ID."""
        return self._events.get(event_id)

    async def delete_event(self, event_id: str) -> bool:
        """Delete an event."""
        try:
            if self._calendar_service and event_id in self._events:
                self._calendar_service.events().delete(
                    calendarId="primary", eventId=event_id
                ).execute()
        except Exception:
            pass

        if event_id in self._events:
            del self._events[event_id]
            self._save_store()
            return True
        return False


# Singleton instance
calendar_engine = CalendarEngine()
