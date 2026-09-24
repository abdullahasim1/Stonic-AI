"""Slack & Discord bridges — office chat without opening the dashboard."""
import hashlib
import hmac
import os
import time
from typing import Any, Dict, Optional

import httpx


async def _agent_reply(text: str) -> str:
    try:
        from agents.jarvis_agent import JarvisAgent
        # use the singleton agent created by server if available
    except Exception:
        pass
    try:
        import server  # circular-safe at request time
        res = await server.agent.execute_command(text, target_agent="STONIC")
        return (res or {}).get("response") or ""
    except Exception:
        return ""


class SlackBridge:
    """Slack Events API + chat.postMessage (httpx only, no SDK)."""

    def __init__(self):
        self.bot_token = os.environ.get("SLACK_BOT_TOKEN", "").strip()
        self.signing_secret = os.environ.get("SLACK_SIGNING_SECRET", "").strip()

    @property
    def configured(self) -> bool:
        return bool(self.bot_token)

    def get_status(self) -> Dict:
        return {"configured": self.configured, "signing_secret_set": bool(self.signing_secret)}

    def verify_signature(self, timestamp: str, signature: str, body: bytes) -> bool:
        if not self.signing_secret:
            return True  # not configured — allow local testing
        try:
            if abs(time.time() - float(timestamp)) > 60 * 5:
                return False
            basestring = f"v0:{timestamp.decode() if isinstance(timestamp, bytes) else timestamp}:{body.decode()}"
            expected = "v0=" + hmac.new(
                self.signing_secret.encode(), basestring.encode(), hashlib.sha256
            ).hexdigest()
            return hmac.compare_digest(expected, signature)
        except Exception:
            return False

    async def send(self, channel: str, text: str) -> Dict:
        if not self.configured:
            return {"success": False, "error": "SLACK_BOT_TOKEN not set"}
        async with httpx.AsyncClient(timeout=15) as client:
            res = await client.post(
                "https://slack.com/api/chat.postMessage",
                headers={"Authorization": f"Bearer {self.bot_token}"},
                json={"channel": channel, "text": text},
            )
            data = res.json()
            return {"success": data.get("ok", False), "error": data.get("error")}

    async def handle_event(self, payload: Dict) -> Dict:
        """Handle Slack events URL verification + messages."""
        if payload.get("type") == "url_verification":
            return {"challenge": payload.get("challenge", "")}
        event = payload.get("event") or {}
        if event.get("type") not in ("message", "app_mention"):
            return {"ok": True}
        if event.get("bot_id") or event.get("subtype"):
            return {"ok": True}
        text = (event.get("text") or "").strip()
        if not text:
            return {"ok": True}
        reply = await _agent_reply(text) or "Samajh nahi aaya, dobara bolo."
        await self.send(event.get("channel", ""), reply)
        return {"ok": True, "replied": True}


class DiscordBridge:
    """Discord bot via gateway-free REST + interactions webhook."""

    def __init__(self):
        self.bot_token = os.environ.get("DISCORD_BOT_TOKEN", "").strip()
        self.public_key = os.environ.get("DISCORD_PUBLIC_KEY", "").strip()

    @property
    def configured(self) -> bool:
        return bool(self.bot_token)

    def get_status(self) -> Dict:
        return {"configured": self.configured, "public_key_set": bool(self.public_key)}

    async def send(self, channel_id: str, text: str) -> Dict:
        if not self.configured:
            return {"success": False, "error": "DISCORD_BOT_TOKEN not set"}
        async with httpx.AsyncClient(timeout=15) as client:
            res = await client.post(
                f"https://discord.com/api/v10/channels/{channel_id}/messages",
                headers={"Authorization": f"Bot {self.bot_token}"},
                json={"content": text[:2000]},
            )
            if res.status_code in (200, 201):
                return {"success": True}
            return {"success": False, "error": res.text[:200]}

    async def handle_interaction(self, payload: Dict) -> Dict:
        """Discord PING + APPLICATION_COMMAND (chat) interactions."""
        if payload.get("type") == 1:  # PING
            return {"type": 1}
        if payload.get("type") == 2:  # APPLICATION_COMMAND
            data = payload.get("data", {})
            text = data.get("options", [{}])[0].get("value", "") if data.get("options") else data.get("name", "")
            reply = await _agent_reply(text) or "Kuch nahi samjha."
            return {"type": 4, "data": {"content": reply[:2000]}}
        return {"type": 4, "data": {"content": "Unsupported interaction."}}


slack_bridge = SlackBridge()
discord_bridge = DiscordBridge()
