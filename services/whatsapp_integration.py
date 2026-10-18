"""
WhatsApp transport 3 of 3 — META BUSINESS CLOUD API.

Official WhatsApp Business Cloud API path: webhook verification
(X-Hub-Signature-256), verify-token handshake, template messaging.
Used by server.py for the Meta webhook endpoints.

The other two WhatsApp modules are DIFFERENT transports, not duplicates:
- services/whatsapp_simple_bridge.py ... personal bridge (whatsapp-web.js,
  QR pairing, real-time inbound); the server's always-on WhatsApp link.
- services/whatsapp_service.py ......... ADB phone automation (drives the
  Android app via taps); used by reminder_service for reminders.
"""
import os
import time
import hashlib
import hmac
import httpx
from typing import Dict, List
from services.base_integration import BaseIntegration


class WhatsAppIntegration(BaseIntegration):
    """Full WhatsApp integration — send, receive, contacts, auto-reply."""

    _credential_attrs = ("api_token", "phone_number_id")
    _credential_label = "api_token_set"

    def _extra_status(self) -> Dict:
        return {
            "phone_number_id": self.phone_number_id or "Not set",
            "cached_contacts": len(self._contacts_cache),
            "cached_messages": len(self._message_cache),
        }


    def __init__(self):
        self.api_token = os.getenv("WHATSAPP_API_TOKEN", "")
        self.phone_number_id = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
        self.verify_token = os.getenv("WHATSAPP_VERIFY_TOKEN", "stonic_verify")
        self.base_url = "https://graph.facebook.com/v18.0"
        self._webhook_handlers = []
        self._message_cache = []
        self._contacts_cache = {}
        self._last_sync = 0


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

    def verify_webhook_signature(self, signature_header: str, raw_body: bytes) -> bool:
        """Verify Meta's X-Hub-Signature-256 HMAC-SHA256 signature.

        Fail closed: if WHATSAPP_APP_SECRET is not configured, every request
        is rejected (a webhook that can't be verified must not be trusted).
        """
        secret = os.getenv("WHATSAPP_APP_SECRET", "")
        if not secret:
            return False
        if not signature_header or not signature_header.startswith("sha256="):
            return False
        expected = hmac.new(secret.encode(), raw_body, hashlib.sha256).hexdigest()
        return hmac.compare_digest("sha256=" + expected, signature_header)

    def check_verify_token(self, token: str) -> bool:
        """Check Meta's hub.verify_token during the webhook handshake."""
        return bool(self.verify_token) and hmac.compare_digest(token, self.verify_token)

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
