"""
WhatsApp Full Integration Service
Send/receive messages, manage chats, auto-reply, contacts.
Uses WhatsApp Business API or web-based bridge.
"""
import os
import json
import time
import asyncio
import httpx
from typing import Optional, Dict, List, Any
from datetime import datetime


class WhatsAppIntegration:
    """Full WhatsApp integration — send, receive, contacts, auto-reply."""

    def __init__(self):
        self.api_token = os.getenv("WHATSAPP_API_TOKEN", "")
        self.phone_number_id = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
        self.verify_token = os.getenv("WHATSAPP_VERIFY_TOKEN", "stonic_verify")
        self.base_url = "https://graph.facebook.com/v18.0"
        self._webhook_handlers = []
        self._message_cache = []
        self._contacts_cache = {}
        self._last_sync = 0

    @property
    def is_configured(self) -> bool:
        return bool(self.api_token and self.phone_number_id)

    def get_status(self) -> Dict:
        return {
            "configured": self.is_configured,
            "phone_number_id": self.phone_number_id or "Not set",
            "api_token_set": bool(self.api_token),
            "cached_contacts": len(self._contacts_cache),
            "cached_messages": len(self._message_cache),
        }

    async def send_message(self, to: str, message: str, msg_type: str = "text") -> Dict:
        """Send a WhatsApp message."""
        if not self.is_configured:
            return {"success": False, "error": "WhatsApp API not configured"}

        url = f"{self.base_url}/{self.phone_number_id}/messages"
        headers = {
            "Authorization": f"Bearer {self.api_token}",
            "Content-Type": "application/json"
        }

        payload = {
            "messaging_product": "whatsapp",
            "to": to,
            "type": msg_type,
        }

        if msg_type == "text":
            payload["text"] = {"body": message}
        elif msg_type == "image":
            payload["image"] = {"link": message}
        elif msg_type == "document":
            payload["document"] = {"link": message, "caption": ""}
        elif msg_type == "audio":
            payload["audio"] = {"link": message}
        elif msg_type == "location":
            payload["location"] = message  # {"latitude": ..., "longitude": ..., "name": ...}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.post(url, json=payload, headers=headers)
                data = res.json()

            if res.status_code == 200:
                msg_id = data.get("messages", [{}])[0].get("id", "")
                self._message_cache.append({
                    "id": msg_id, "to": to, "message": message,
                    "type": msg_type, "timestamp": time.time(), "direction": "outgoing"
                })
                return {"success": True, "message_id": msg_id}
            else:
                return {"success": False, "error": data.get("error", {}).get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def send_template(self, to: str, template_name: str, lang_code: str = "en_US", params: List = None) -> Dict:
        """Send a WhatsApp template message."""
        if not self.is_configured:
            return {"success": False, "error": "WhatsApp API not configured"}

        url = f"{self.base_url}/{self.phone_number_id}/messages"
        headers = {
            "Authorization": f"Bearer {self.api_token}",
            "Content-Type": "application/json"
        }

        template = {
            "name": template_name,
            "language": {"code": lang_code}
        }
        if params:
            template["components"] = [{"type": "body", "parameters": [{"type": "text", "text": p} for p in params]}]

        payload = {
            "messaging_product": "whatsapp",
            "to": to,
            "type": "template",
            "template": template
        }

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.post(url, json=payload, headers=headers)
                data = res.json()

            if res.status_code == 200:
                return {"success": True, "message_id": data.get("messages", [{}])[0].get("id", "")}
            else:
                return {"success": False, "error": data.get("error", {}).get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def get_contacts(self, search: str = "") -> List[Dict]:
        """Get WhatsApp contacts."""
        # Return cached contacts or empty
        contacts = list(self._contacts_cache.values())
        if search:
            search_lower = search.lower()
            contacts = [c for c in contacts if search_lower in c.get("name", "").lower() or search_lower in c.get("phone", "").lower()]
        return contacts

    async def get_chat_history(self, phone: str, limit: int = 20) -> List[Dict]:
        """Get chat history for a phone number."""
        messages = [m for m in self._message_cache if m.get("to") == phone or m.get("from") == phone]
        messages.sort(key=lambda x: x.get("timestamp", 0), reverse=True)
        return messages[:limit]

    async def get_unread(self) -> List[Dict]:
        """Get unread messages."""
        return [m for m in self._message_cache if not m.get("read", False)]

    async def mark_read(self, message_ids: List[str]) -> Dict:
        """Mark messages as read."""
        for mid in message_ids:
            for msg in self._message_cache:
                if msg.get("id") == mid:
                    msg["read"] = True
        return {"success": True, "marked": len(message_ids)}

    async def process_webhook(self, payload: Dict) -> Dict:
        """Process incoming WhatsApp webhook."""
        try:
            entries = payload.get("entry", [])
            for entry in entries:
                changes = entry.get("changes", [])
                for change in changes:
                    value = change.get("value", {})
                    messages = value.get("messages", [])
                    for msg in messages:
                        incoming = {
                            "id": msg.get("id", ""),
                            "from": msg.get("from", ""),
                            "message": msg.get("text", {}).get("body", ""),
                            "type": msg.get("type", "text"),
                            "timestamp": int(msg.get("timestamp", 0)),
                            "direction": "incoming",
                            "read": False
                        }
                        self._message_cache.append(incoming)

                        # Notify handlers
                        for handler in self._webhook_handlers:
                            try:
                                await handler(incoming)
                            except Exception:
                                pass

            return {"success": True}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def on_message(self, handler):
        """Register incoming message handler."""
        self._webhook_handlers.append(handler)


# Singleton
whatsapp = WhatsAppIntegration()
