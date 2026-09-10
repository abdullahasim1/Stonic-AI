"""
Phone Integration Service — ADB-based phone control (calls, SMS, WhatsApp, contacts, notifications)
"""

import json
import asyncio
from pathlib import Path
from datetime import datetime
from typing import Any, Optional
from dataclasses import dataclass, field, asdict

from services.config import config


@dataclass
class Device:
    serial: str
    state: str
    model: str = ""
    name: str = ""
    connected_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class PhoneNotification:
    package: str
    title: str
    text: str
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class PhoneIntegration:
    """ADB phone control for calls, SMS, WhatsApp, contacts, notifications."""

    def __init__(self) -> None:
        self._data_path: Path = Path(__file__).parent.parent / "data" / "phone.json"
        self._cache: dict[str, Any] = {"devices": [], "notifications": [], "contacts": []}
        self._load()

    def _load(self) -> None:
        try:
            if self._data_path.exists():
                with open(self._data_path) as f:
                    self._cache = json.load(f)
        except Exception:
            self._cache = {"devices": [], "notifications": [], "contacts": []}

    def _save(self) -> None:
        try:
            self._data_path.parent.mkdir(exist_ok=True)
            with open(self._data_path, "w") as f:
                json.dump(self._cache, f, indent=2)
        except Exception:
            pass

    async def _run_adb(self, *args: str, device: Optional[str] = None, timeout: int = 15) -> str:
        """Run an ADB command and return stdout."""
        cmd = ["adb"]
        if device:
            cmd.extend(["-s", device])
        cmd.extend(args)
        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
            return stdout.decode("utf-8", errors="replace").strip()
        except asyncio.TimeoutError:
            return ""
        except FileNotFoundError:
            return ""
        except Exception:
            return ""

    async def list_devices(self) -> list[dict[str, Any]]:
        """List connected ADB devices."""
        output = await self._run_adb("devices", "-l")
        devices: list[dict[str, Any]] = []
        for line in output.splitlines()[1:]:
            parts = line.split()
            if len(parts) >= 2 and parts[1] == "device":
                serial = parts[0]
                model = ""
                for p in parts[2:]:
                    if p.startswith("model:"):
                        model = p.split(":", 1)[1]
                devices.append({"serial": serial, "state": "device", "model": model})
        self._cache["devices"] = devices
        self._save()
        return devices

    async def get_notifications(self) -> list[dict[str, Any]]:
        """Read phone notifications via ADB."""
        output = await self._run_adb("shell", "dumpsys", "notification", "--noredact")
        notifications: list[dict[str, Any]] = []
        current: dict[str, str] = {}
        for line in output.splitlines():
            line = line.strip()
            if line.startswith("pkg="):
                if current:
                    notifications.append(current)
                current = {"package": line.split("=", 1)[1], "title": "", "text": ""}
            elif line.startswith("title="):
                current["title"] = line.split("=", 1)[1].strip('"')
            elif line.startswith("text="):
                current["text"] = line.split("=", 1)[1].strip('"')
        if current:
            notifications.append(current)
        for n in notifications:
            n.setdefault("timestamp", datetime.now().isoformat())
        self._cache["notifications"] = notifications
        self._save()
        return notifications

    async def send_sms(self, number: str, message: str) -> dict[str, Any]:
        """Send SMS via ADB (am start intent)."""
        result = await self._run_adb(
            "shell", "am", "start",
            "-a", "android.intent.action.SENDTO",
            "-d", f"sms:{number}",
            "--es", "sms_body", message,
            "--ez", "exit_on_sent", "true",
        )
        sent = bool(result)
        return {"success": sent, "number": number, "message": message}

    async def make_call(self, number: str) -> dict[str, Any]:
        """Initiate a phone call via ADB."""
        result = await self._run_adb(
            "shell", "am", "start",
            "-a", "android.intent.action.CALL",
            "-d", f"tel:{number}",
        )
        return {"success": bool(result), "number": number, "action": "call_started"}

    async def end_call(self) -> dict[str, Any]:
        """Hang up current call."""
        result = await self._run_adb(
            "shell", "input", "keyevent", "KEYCODE_ENDCALL",
        )
        return {"success": bool(result), "action": "call_ended"}

    async def get_contacts(self, query: Optional[str] = None) -> list[dict[str, Any]]:
        """Fetch contacts from phone via content provider query."""
        output = await self._run_adb(
            "shell", "content", "query",
            "--uri", "content://com.android.contacts/contacts",
            "--projection", "display_name:_id",
        )
        contacts: list[dict[str, Any]] = []
        for line in output.splitlines():
            if "Row:" in line:
                try:
                    name_part = line.split("display_name=")[1].split(",")[0].strip()
                    id_part = line.split("_id=")[1].split(")")[0].strip()
                    contacts.append({"id": id_part, "name": name_part})
                except (IndexError, ValueError):
                    continue
        if query:
            q = query.lower()
            contacts = [c for c in contacts if q in c["name"].lower()]
        self._cache["contacts"] = contacts[:100]
        self._save()
        return contacts

    async def get_call_log(self, limit: int = 20) -> list[dict[str, Any]]:
        """Fetch recent call log."""
        output = await self._run_adb(
            "shell", "content", "query",
            "--uri", "content://call_log/calls",
            "--projection", "number:type:date:name:duration",
        )
        calls: list[dict[str, Any]] = []
        for line in output.splitlines():
            if "Row:" in line:
                try:
                    data = line.split("number=")[1]
                    number = data.split(",")[0].strip()
                    call_type = data.split("type=")[1].split(",")[0].strip()
                    calls.append({
                        "number": number,
                        "type": call_type,
                        "timestamp": datetime.now().isoformat(),
                    })
                except (IndexError, ValueError):
                    continue
        return calls[:limit]

    async def get_sms(self, limit: int = 20) -> list[dict[str, Any]]:
        """Fetch recent SMS messages."""
        output = await self._run_adb(
            "shell", "content", "query",
            "--uri", "content://sms/inbox",
            "--projection", "address:body:date",
        )
        messages: list[dict[str, Any]] = []
        for line in output.splitlines():
            if "Row:" in line:
                try:
                    data = line.split("address=")[1]
                    address = data.split(",")[0].strip()
                    body = data.split("body=")[1].split(",")[0].strip()
                    messages.append({
                        "address": address,
                        "body": body,
                        "timestamp": datetime.now().isoformat(),
                    })
                except (IndexError, ValueError):
                    continue
        return messages[:limit]

    async def install_app(self, apk_path: str) -> dict[str, Any]:
        """Install APK on device."""
        result = await self._run_adb("install", "-r", apk_path, timeout=60)
        success = "Success" in result or "already exists" in result
        return {"success": success, "apk": apk_path, "output": result}

    async def get_installed_apps(self) -> list[str]:
        """List installed packages."""
        output = await self._run_adb("shell", "pm", "list", "packages")
        packages = []
        for line in output.splitlines():
            if line.startswith("package:"):
                packages.append(line.split(":", 1)[1])
        return packages

    async def screenshot(self) -> Optional[str]:
        """Take a screenshot and return local path."""
        remote = "/sdcard/screenshot.png"
        local = str(self._data_path.parent / "phone_screenshot.png")
        await self._run_adb("shell", "screencap", "-p", remote)
        await self._run_adb("pull", remote, local)
        await self._run_adb("shell", "rm", remote)
        return local if Path(local).exists() else None

    async def get_battery(self) -> dict[str, Any]:
        """Get battery status."""
        output = await self._run_adb("shell", "dumpsys", "battery")
        info: dict[str, str] = {}
        for line in output.splitlines():
            if ":" in line:
                key, val = line.strip().split(":", 1)
                info[key.strip()] = val.strip()
        return {
            "level": info.get("level", "unknown"),
            "status": info.get("status", "unknown"),
            "health": info.get("health", "unknown"),
            "temperature": info.get("temperature", "unknown"),
        }

    async def get_wifi(self) -> dict[str, Any]:
        """Get WiFi status."""
        output = await self._run_adb("shell", "dumpsys", "wifi")
        info: dict[str, str] = {}
        for line in output.splitlines():
            if "Wi-Fi is" in line:
                info["state"] = line.strip()
            elif "mWifiInfo" in line:
                info["info"] = line.strip()[:200]
        return info or {"state": "unknown"}

    async def run_command(self, cmd: str) -> dict[str, Any]:
        """Run an arbitrary ADB shell command."""
        parts = cmd.split()
        output = await self._run_adb("shell", *parts)
        return {"command": cmd, "output": output}

    async def send_whatsapp(self, contact: str, message: str) -> dict[str, Any]:
        """Open WhatsApp chat with pre-filled message via intent."""
        result = await self._run_adb(
            "shell", "am", "start",
            "-a", "android.intent.action.SEND",
            "--type", "text/plain",
            "--es", "android.intent.extra.TEXT", message,
            "-n", "com.whatsapp/.ContactPicker",
        )
        return {"success": bool(result), "contact": contact, "message": message}


phone_integration = PhoneIntegration()
