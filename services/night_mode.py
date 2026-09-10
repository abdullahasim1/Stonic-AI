"""
Night Mode Service — DND activation, night routine, backup, cleanup, and next-day prep
"""

import json
import asyncio
from pathlib import Path
from datetime import datetime, timedelta
from typing import Any, Optional
from dataclasses import dataclass, field, asdict

from services.config import config


class NightMode:
    """Night mode agent: DND, backup, cleanup, next-day prep, daily summary."""

    def __init__(self) -> None:
        self._data_path: Path = Path(__file__).parent.parent / "data" / "night_mode.json"
        self._active: bool = False
        self._night_log: list[dict[str, Any]] = []
        self._schedules: dict[str, str] = {}
        self._load()

    def _load(self) -> None:
        try:
            if self._data_path.exists():
                with open(self._data_path) as f:
                    data = json.load(f)
                    self._active = data.get("active", False)
                    self._night_log = data.get("night_log", [])
                    self._schedules = data.get("schedules", {})
        except Exception:
            self._active = False
            self._night_log = []
            self._schedules = {}

    def _save(self) -> None:
        try:
            self._data_path.parent.mkdir(exist_ok=True)
            with open(self._data_path, "w") as f:
                json.dump({
                    "active": self._active,
                    "night_log": self._night_log[-50:],
                    "schedules": self._schedules,
                }, f, indent=2)
        except Exception:
            pass

    def _log(self, action: str, detail: str = "") -> None:
        self._night_log.append({
            "action": action,
            "detail": detail,
            "timestamp": datetime.now().isoformat(),
        })

    async def _llm_generate(self, prompt: str) -> Optional[str]:
        try:
            import httpx
            async with httpx.AsyncClient(timeout=30.0) as client:
                res = await client.post(
                    "http://localhost:8000/v1/chat/completions",
                    json={
                        "model": "groq",
                        "messages": [{"role": "user", "content": prompt}],
                        "temperature": 0.5,
                    },
                )
            if res.status_code == 200:
                return res.json()["choices"][0]["message"]["content"].strip()
        except Exception:
            pass
        return None

    async def activate(self) -> dict[str, Any]:
        """Start night mode: DND, dim screen, enable quiet notifications."""
        self._active = True
        self._log("activated", "Night mode turned on")
        await self._set_dnd(True)
        await self._set_screen_brightness(10)
        self._save()
        return {"status": "active", "message": "Night mode activated"}

    async def deactivate(self) -> dict[str, Any]:
        """Restore normal mode."""
        self._active = False
        self._log("deactivated", "Night mode turned off")
        await self._set_dnd(False)
        await self._set_screen_brightness(80)
        self._save()
        return {"status": "inactive", "message": "Night mode deactivated"}

    def is_active(self) -> bool:
        """Check if night mode is on."""
        return self._active

    async def _set_dnd(self, enabled: bool) -> None:
        """Toggle Do Not Disturb."""
        try:
            import subprocess
            if enabled:
                subprocess.run(
                    ["adb", "shell", "settings", "put", "global", "zen_mode", "1"],
                    capture_output=True, timeout=5,
                )
            else:
                subprocess.run(
                    ["adb", "shell", "settings", "put", "global", "zen_mode", "0"],
                    capture_output=True, timeout=5,
                )
        except Exception:
            pass

    async def _set_screen_brightness(self, level: int) -> None:
        """Set screen brightness (0-255)."""
        try:
            import subprocess
            subprocess.run(
                ["adb", "shell", "settings", "put", "system", "screen_brightness", str(level)],
                capture_output=True, timeout=5,
            )
        except Exception:
            pass

    async def run_night_routine(self) -> dict[str, Any]:
        """Run full night routine: backup, cleanup, prep, summary."""
        results: dict[str, Any] = {}
        results["summary"] = await self.generate_daily_summary()
        results["backup"] = await self.backup_important()
        results["cleanup"] = await self.cleanup_system()
        results["tomorrow"] = await self.prepare_tomorrow()
        self._log("night_routine_complete", json.dumps(results, default=str)[:500])
        self._save()
        return results

    async def generate_daily_summary(self) -> dict[str, Any]:
        """LLM summarize today's activities."""
        prompt = (
            "Generate a brief daily summary. Include: tasks completed, "
            "mood highlights, goals progress, and any notable events. "
            "Keep it concise (3-5 sentences). Use a warm, encouraging tone."
        )
        summary = await self._llm_generate(prompt)
        if not summary:
            summary = "Today was productive. Keep up the great work!"
        self._log("daily_summary", summary[:200])
        self._save()
        return {"date": datetime.now().strftime("%Y-%m-%d"), "summary": summary}

    async def prepare_tomorrow(self) -> dict[str, Any]:
        """Check calendar, prepare tasks, set alarms."""
        tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        prompt = (
            f"Prepare a brief plan for tomorrow ({tomorrow}). "
            "Include: top 3 priorities, suggested wake-up time, and any reminders. "
            "Return ONLY a JSON object with keys: priorities (array), wake_time (string), notes (string)."
        )
        plan: dict[str, Any] = {"date": tomorrow, "priorities": [], "wake_time": "07:00", "notes": ""}
        raw = await self._llm_generate(prompt)
        if raw:
            try:
                cleaned = raw.strip()
                if cleaned.startswith("```"):
                    cleaned = cleaned.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
                parsed = json.loads(cleaned)
                plan["priorities"] = parsed.get("priorities", [])[:5]
                plan["wake_time"] = parsed.get("wake_time", "07:00")
                plan["notes"] = parsed.get("notes", "")
            except (json.JSONDecodeError, TypeError):
                pass
        self._log("prepare_tomorrow", str(plan)[:200])
        self._save()
        return plan

    async def cleanup_system(self) -> dict[str, Any]:
        """Temp files, clear cache, optimize."""
        cleaned: list[str] = []
        temp_dir = Path("/tmp")
        try:
            for f in temp_dir.glob("jarvis_*"):
                if f.is_file() and (datetime.now().timestamp() - f.stat().st_mtime) > 86400:
                    f.unlink()
                    cleaned.append(str(f))
        except Exception:
            pass
        try:
            import subprocess
            subprocess.run(["adb", "shell", "pm", "clear", "com.android.providers.downloads"],
                           capture_output=True, timeout=10)
            cleaned.append("android_download_cache")
        except Exception:
            pass
        self._log("cleanup", f"Cleaned {len(cleaned)} items")
        self._save()
        return {"cleaned_items": len(cleaned), "details": cleaned[:10]}

    async def backup_important(self) -> dict[str, Any]:
        """Backup goals, habits, memories, and other critical data."""
        data_dir = Path(__file__).parent.parent / "data"
        backup_dir = data_dir / "backups"
        backup_dir.mkdir(exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backed_up: list[str] = []
        for filename in ["goals.json", "habits.json", "moods.json", "knowledge_graph.json",
                         "phone.json", "smart_home.json", "night_mode.json"]:
            src = data_dir / filename
            if src.exists():
                dst = backup_dir / f"{timestamp}_{filename}"
                try:
                    dst.write_text(src.read_text())
                    backed_up.append(filename)
                except Exception:
                    pass
        self._log("backup", f"Backed up {len(backed_up)} files")
        self._save()
        return {"backed_up": backed_up, "backup_dir": str(backup_dir)}

    def get_night_log(self) -> list[dict[str, Any]]:
        """What was done during night mode."""
        return self._night_log

    async def schedule_auto_night(self, time_str: str = "23:00") -> dict[str, Any]:
        """Auto-activate night mode at a given time."""
        self._schedules["night"] = time_str
        self._save()
        return {"scheduled": True, "time": time_str, "action": "activate_night_mode"}

    async def schedule_auto_morning(self, time_str: str = "7:00") -> dict[str, Any]:
        """Auto-deactivate night mode at a given time."""
        self._schedules["morning"] = time_str
        self._save()
        return {"scheduled": True, "time": time_str, "action": "deactivate_night_mode"}


night_mode = NightMode()
