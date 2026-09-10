"""
Home Assistant Integration Service
Control smart home devices, automations, states.
"""
import os
import httpx
from typing import Optional, Dict, List, Any


class HomeAssistantIntegration:
    """Home Assistant API — entities, services, automations."""

    def __init__(self):
        self.url = os.getenv("HOMEASSISTANT_URL", "http://localhost:8123")
        self.token = os.getenv("HOMEASSISTANT_TOKEN", "")

    @property
    def is_configured(self) -> bool:
        return bool(self.url and self.token)

    def get_status(self) -> Dict:
        return {
            "configured": self.is_configured,
            "url": self.url,
            "token_set": bool(self.token),
        }

    def _headers(self) -> Dict:
        return {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }

    async def get_states(self, domain: str = "") -> Dict:
        """Get all entity states or filter by domain (light, switch, sensor, etc)."""
        if not self.is_configured:
            return {"success": False, "error": "Home Assistant not configured"}

        try:
            async with httpx.AsyncClient(timeout=30, verify=False) as client:
                res = await client.get(f"{self.url}/api/states", headers=self._headers())
                data = res.json()

            if res.status_code == 200:
                entities = data
                if domain:
                    entities = [e for e in entities if e.get("entity_id", "").startswith(domain + ".")]
                result = [{"entity_id": e.get("entity_id"), "state": e.get("state"),
                           "attributes": e.get("attributes", {}), "last_changed": e.get("last_changed")}
                          for e in entities]
                return {"success": True, "entities": result, "count": len(result)}
            else:
                return {"success": False, "error": data.get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def get_entity(self, entity_id: str) -> Dict:
        """Get single entity state."""
        if not self.is_configured:
            return {"success": False, "error": "Home Assistant not configured"}

        try:
            async with httpx.AsyncClient(timeout=30, verify=False) as client:
                res = await client.get(f"{self.url}/api/states/{entity_id}", headers=self._headers())
                data = res.json()

            if res.status_code == 200:
                return {"success": True, "entity": {
                    "entity_id": data.get("entity_id"), "state": data.get("state"),
                    "attributes": data.get("attributes", {}), "last_changed": data.get("last_changed"),
                }}
            else:
                return {"success": False, "error": data.get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def call_service(self, domain: str, service: str, entity_id: str, data: Dict = None) -> Dict:
        """Call a Home Assistant service (light.turn_on, switch.turn_off, etc)."""
        if not self.is_configured:
            return {"success": False, "error": "Home Assistant not configured"}

        payload = {"entity_id": entity_id}
        if data:
            payload.update(data)

        try:
            async with httpx.AsyncClient(timeout=30, verify=False) as client:
                res = await client.post(
                    f"{self.url}/api/services/{domain}/{service}",
                    json=payload, headers=self._headers()
                )

            if res.status_code == 200:
                return {"success": True, "domain": domain, "service": service, "entity_id": entity_id}
            else:
                return {"success": False, "error": res.text}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def toggle_light(self, entity_id: str, state: str = "toggle", brightness: int = None, color: str = None) -> Dict:
        """Toggle/turn on/off a light."""
        data = {}
        if brightness is not None:
            data["brightness"] = brightness
        if color:
            data["color_name"] = color

        service = f"turn_{state}" if state in ("on", "off") else "toggle"
        return await self.call_service("light", service, entity_id, data)

    async def toggle_switch(self, entity_id: str, state: str = "toggle") -> Dict:
        """Toggle a switch."""
        service = f"turn_{state}" if state in ("on", "off") else "toggle"
        return await self.call_service("switch", service, entity_id)

    async def set_climate(self, entity_id: str, temperature: float = None, mode: str = None) -> Dict:
        """Set climate/thermostat."""
        data = {}
        if temperature is not None:
            data["temperature"] = temperature
        if mode:
            data["hvac_mode"] = mode
        return await self.call_service("climate", "set_temperature", entity_id, data)

    async def play_media(self, entity_id: str, media_content_id: str, media_content_type: str = "music") -> Dict:
        """Play media on a speaker."""
        return await self.call_service("media_player", "play_media", entity_id, {
            "media_content_id": media_content_id,
            "media_content_type": media_content_type
        })

    async def send_notification(self, title: str, message: str, target: str = "") -> Dict:
        """Send a notification via Home Assistant."""
        data = {"title": title, "message": message}
        if target:
            data["target"] = target

        try:
            async with httpx.AsyncClient(timeout=30, verify=False) as client:
                res = await client.post(
                    f"{self.url}/api/services/notify/notify",
                    json=data, headers=self._headers()
                )
            return {"success": res.status_code == 200}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def get_automations(self) -> Dict:
        """Get all automations."""
        if not self.is_configured:
            return {"success": False, "error": "Home Assistant not configured"}

        try:
            async with httpx.AsyncClient(timeout=30, verify=False) as client:
                res = await client.get(f"{self.url}/api/states", headers=self._headers())
                data = res.json()

            if res.status_code == 200:
                automations = [{"entity_id": e.get("entity_id"), "state": e.get("state"),
                                "last_triggered": e.get("attributes", {}).get("last_triggered")}
                               for e in data if e.get("entity_id", "").startswith("automation.")]
                return {"success": True, "automations": automations}
            else:
                return {"success": False, "error": data.get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def trigger_automation(self, entity_id: str) -> Dict:
        """Trigger an automation."""
        return await self.call_service("automation", "trigger", entity_id)


# Singleton
home_assistant = HomeAssistantIntegration()
