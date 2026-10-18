"""
Smart Home Service — MQTT/HTTP device control for lights, AC, fans, switches, sensors
"""

import json
from pathlib import Path
from datetime import datetime
from typing import Any, Optional
from dataclasses import dataclass, field, asdict



@dataclass
class Device:
    id: str
    name: str
    type: str  # light, ac, fan, switch, sensor
    state: dict[str, Any] = field(default_factory=dict)
    room: str = ""
    last_updated: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class SmartHome:
    """Smart home device control via MQTT with HTTP fallback."""

    def __init__(self) -> None:
        self._data_path: Path = Path(__file__).parent.parent / "data" / "smart_home.json"
        self._devices: dict[str, dict[str, Any]] = {}
        self._scenes: dict[str, dict[str, Any]] = {}
        self._schedules: list[dict[str, Any]] = []
        self._mqtt_client: Any = None
        self._load()

    def _load(self) -> None:
        try:
            if self._data_path.exists():
                with open(self._data_path) as f:
                    data = json.load(f)
                    self._devices = data.get("devices", {})
                    self._scenes = data.get("scenes", {})
                    self._schedules = data.get("schedules", [])
        except Exception:
            self._devices = {}
            self._scenes = {}
            self._schedules = []

    def _save(self) -> None:
        try:
            self._data_path.parent.mkdir(exist_ok=True)
            with open(self._data_path, "w") as f:
                json.dump({
                    "devices": self._devices,
                    "scenes": self._scenes,
                    "schedules": self._schedules,
                }, f, indent=2)
        except Exception:
            pass

    async def _connect_mqtt(self) -> bool:
        """Attempt to connect to MQTT broker."""
        try:
            import paho.mqtt.client as mqtt
            self._mqtt_client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
            self._mqtt_client.connect("localhost", 1883, 5)
            self._mqtt_client.loop_start()
            return True
        except Exception:
            self._mqtt_client = None
            return False

    async def _publish_mqtt(self, topic: str, payload: str) -> bool:
        """Publish to MQTT topic."""
        if self._mqtt_client:
            try:
                self._mqtt_client.publish(topic, payload)
                return True
            except Exception:
                pass
        return False

    async def _http_control(self, device_id: str, action: str, params: dict[str, Any]) -> bool:
        """Fallback HTTP control."""
        try:
            import httpx
            from services.config import config
            base = config.api_endpoints.SMART_HOME_BASE_URL.rstrip("/")
            async with httpx.AsyncClient(timeout=5.0) as client:
                res = await client.post(
                    f"{base}/devices/{device_id}/control",
                    json={"action": action, "params": params},
                )
                return res.status_code == 200
        except Exception:
            return False

    async def discover_devices(self) -> list[dict[str, Any]]:
        """Scan network for smart home devices (MQTT discovery or local scan)."""
        discovered: list[dict[str, Any]] = []
        try:
            import httpx
            async with httpx.AsyncClient(timeout=5.0) as client:
                for port in [80, 443, 8080, 8443, 1883]:
                    try:
                        res = await client.get(f"http://192.168.1.{port % 256}:{port}/api/status")
                        if res.status_code == 200:
                            discovered.append({"ip": f"192.168.1.{port % 256}", "port": port})
                    except Exception:
                        continue
        except Exception:
            pass
        return discovered

    async def get_devices(self) -> list[dict[str, Any]]:
        """Return all registered devices."""
        return list(self._devices.values())

    async def control_device(self, device_id: str, action: str, params: Optional[dict[str, Any]] = None) -> dict[str, Any]:
        """Control a device: on/off/dim/temp."""
        device = self._devices.get(device_id)
        if not device:
            return {"error": f"Device {device_id} not found"}
        params = params or {}
        topic = f"home/{device_id}/set"
        payload = json.dumps({"action": action, **params})
        mqtt_ok = await self._publish_mqtt(topic, payload)
        if not mqtt_ok:
            http_ok = await self._http_control(device_id, action, params)
            if not http_ok:
                return {"error": "Failed to reach device"}
        if action == "on":
            device["state"]["power"] = "on"
        elif action == "off":
            device["state"]["power"] = "off"
        elif action == "dim":
            device["state"]["brightness"] = params.get("brightness", 100)
        elif action == "temp":
            device["state"]["temperature"] = params.get("temperature", 24)
        device["last_updated"] = datetime.now().isoformat()
        self._save()
        return {"success": True, "device_id": device_id, "action": action}

    async def get_device_status(self, device_id: str) -> dict[str, Any]:
        """Get current state of a device."""
        device = self._devices.get(device_id)
        if not device:
            return {"error": f"Device {device_id} not found"}
        return device

    async def set_scene(self, scene_name: str) -> dict[str, Any]:
        """Activate a named scene (e.g. 'movie mode', 'sleep')."""
        scene = self._scenes.get(scene_name.lower())
        if not scene:
            return {"error": f"Scene '{scene_name}' not found"}
        applied: list[str] = []
        for device_id, state in scene.get("device_states", {}).items():
            result = await self.control_device(device_id, "set", state)
            if "success" in result:
                applied.append(device_id)
        return {"success": True, "scene": scene_name, "applied_to": applied}

    async def create_scene(self, name: str, device_states: dict[str, dict[str, Any]]) -> dict[str, Any]:
        """Save a scene configuration."""
        scene_name = name.lower()
        self._scenes[scene_name] = {
            "name": name,
            "device_states": device_states,
            "created_at": datetime.now().isoformat(),
        }
        self._save()
        return {"success": True, "scene": name}

    async def get_scenes(self) -> list[dict[str, Any]]:
        """List available scenes."""
        return list(self._scenes.values())

    async def schedule_device(self, device_id: str, action: str, time_str: str) -> dict[str, Any]:
        """Schedule a device action at a given time (HH:MM)."""
        schedule = {
            "device_id": device_id,
            "action": action,
            "time": time_str,
            "created_at": datetime.now().isoformat(),
            "active": True,
        }
        self._schedules.append(schedule)
        self._save()
        return {"success": True, "schedule": schedule}

    async def get_energy_usage(self) -> dict[str, Any]:
        """Aggregate power consumption from sensor devices."""
        total_watts = 0.0
        per_device: list[dict[str, Any]] = []
        for dev in self._devices.values():
            if dev["type"] in ("light", "ac", "fan", "switch"):
                watts = dev["state"].get("watts", 0)
                total_watts += watts
                per_device.append({"id": dev["id"], "name": dev["name"], "watts": watts})
        return {
            "total_watts": round(total_watts, 1),
            "estimated_monthly_kwh": round(total_watts * 24 * 30 / 1000, 1),
            "devices": per_device,
        }

    async def auto_mode(self, enabled: bool) -> dict[str, Any]:
        """Toggle smart auto-control based on time of day."""
        if enabled:
            hour = datetime.now().hour
            if 22 <= hour or hour < 6:
                await self.set_scene("sleep")
            elif 6 <= hour < 18:
                await self.set_scene("day")
            else:
                await self.set_scene("evening")
        return {"auto_mode": enabled}


smart_home = SmartHome()
