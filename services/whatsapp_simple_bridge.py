"""
WhatsApp Simple Integration — Node.js bridge
Uses whatsapp-web.js for QR-based connection (like WhatsApp Web)
"""
import os
import json
import asyncio
import subprocess
from typing import Optional, Dict, List
from pathlib import Path


class WhatsAppSimpleBridge:
    """Bridge to whatsapp-web.js Node.js process."""

    def __init__(self):
        self.process = None
        self.connected = False
        self.qr = None
        self.contacts = []
        self.status = {}
        self._js_file = Path(__file__).parent / "whatsapp_simple.js"
        self._auth_dir = Path(__file__).parent.parent / ".wwebjs_auth"

    @property
    def is_configured(self) -> bool:
        return True  # Always available — no API key needed

    def get_status(self) -> Dict:
        return {
            "configured": True,
            "connected": self.connected,
            "qr_available": bool(self.qr),
            "contacts_count": len(self.contacts),
            "auth_exists": self._auth_dir.exists(),
            "note": "No API key needed — scan QR code from phone"
        }

    async def start(self) -> Dict:
        """Start the WhatsApp Web.js process."""
        if self.process and self.process.poll() is None:
            return {"success": True, "message": "Already running"}

        try:
            self.process = subprocess.Popen(
                ["node", str(self._js_file)],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=str(Path(__file__).parent.parent),
                env={**os.environ, "NODE_PATH": str(Path(__file__).parent.parent / "node_modules")}
            )

            # Wait a bit for startup
            await asyncio.sleep(3)

            if self.process.poll() is not None:
                stderr = self.process.stderr.read().decode()
                return {"success": False, "error": f"Process died: {stderr[:200]}"}

            return {"success": True, "message": "WhatsApp Web started — scan QR code"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def stop(self) -> Dict:
        """Stop the WhatsApp process."""
        if self.process:
            self.process.terminate()
            self.process = None
            self.connected = False
            return {"success": True, "message": "WhatsApp stopped"}
        return {"success": True, "message": "Not running"}

    async def send_message(self, phone: str, message: str) -> Dict:
        """Send a message via WhatsApp."""
        return await self._send_action("send_message", {"phone": phone, "message": message})

    async def get_contacts(self) -> List[Dict]:
        """Get WhatsApp contacts."""
        result = await self._send_action("get_contacts", {})
        return result.get("contacts", [])

    async def get_chats(self) -> List[Dict]:
        """Get recent chats."""
        result = await self._send_action("get_chats", {})
        return result.get("chats", [])

    async def _send_action(self, action: str, data: Dict) -> Dict:
        """Send action to Node.js process via stdin."""
        if not self.process or self.process.poll() is not None:
            return {"success": False, "error": "WhatsApp not running"}

        try:
            payload = json.dumps({"action": action, **data}) + "\n"
            self.process.stdin.write(payload.encode())
            self.process.stdin.flush()

            # Read response (with timeout)
            import select
            ready = select.select([self.process.stdout], [], [], 10)
            if ready[0]:
                line = self.process.stdout.readline().decode().strip()
                if line:
                    return json.loads(line)
            return {"success": False, "error": "Response timeout"}
        except Exception as e:
            return {"success": False, "error": str(e)}


# Singleton
whatsapp_simple = WhatsAppSimpleBridge()
