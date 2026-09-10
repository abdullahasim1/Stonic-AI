"""
WhatsApp Simple Integration — Node.js bridge
Uses whatsapp-web.js for QR-based connection (like WhatsApp Web)
"""
import os
import json
import asyncio
import subprocess
import select
from typing import Optional, Dict, List
from pathlib import Path


class WhatsAppSimpleBridge:
    """Bridge to whatsapp-web.js Node.js process."""

    def __init__(self):
        self.process = None
        self.connected = False
        self.qr = None
        self.contacts = []
        self._js_file = Path(__file__).parent / "whatsapp_simple.js"
        self._auth_dir = Path(__file__).parent.parent / ".wwebjs_auth"
        self._callbacks = {}

    @property
    def is_configured(self) -> bool:
        return True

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
                stdin=subprocess.PIPE,
                cwd=str(Path(__file__).parent.parent),
                env={**os.environ, "NODE_PATH": str(Path(__file__).parent.parent / "node_modules")},
                bufsize=1
            )

            # Start reading output in background
            asyncio.create_task(self._read_output())

            await asyncio.sleep(2)

            if self.process.poll() is not None:
                stderr = self.process.stderr.read().decode()
                return {"success": False, "error": f"Process died: {stderr[:300]}"}

            return {"success": True, "message": "WhatsApp Web started — scan QR code"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def _read_output(self):
        """Read JSON output from Node.js process."""
        while self.process and self.process.poll() is None:
            try:
                ready = select.select([self.process.stdout], [], [], 1)
                if ready[0]:
                    line = self.process.stdout.readline()
                    if not line:
                        break
                    try:
                        msg = json.loads(line.decode().strip())
                        msg_type = msg.get("type")
                        if msg_type == "qr":
                            self.qr = msg.get("data")
                        elif msg_type == "ready":
                            self.connected = True
                            self.qr = None
                        elif msg_type == "disconnected":
                            self.connected = False
                        elif msg_type == "result":
                            # Store result for callbacks
                            pass
                    except json.JSONDecodeError:
                        pass
            except Exception:
                break

    async def stop(self) -> Dict:
        """Stop the WhatsApp process."""
        if self.process:
            try:
                self.process.stdin.write(json.dumps({"action": "stop"}) + "\n")
                self.process.stdin.flush()
                await asyncio.sleep(1)
            except:
                pass
            self.process.terminate()
            self.process = None
            self.connected = False
            self.qr = None
            return {"success": True, "message": "WhatsApp stopped"}
        return {"success": True, "message": "Not running"}

    async def send_message(self, phone: str, message: str) -> Dict:
        """Send a message via WhatsApp."""
        return await self._send_action({"action": "send_message", "phone": phone, "message": message})

    async def get_contacts(self) -> List[Dict]:
        """Get WhatsApp contacts."""
        result = await self._send_action({"action": "get_contacts"})
        return result.get("contacts", [])

    async def get_chats(self) -> List[Dict]:
        """Get recent chats."""
        result = await self._send_action({"action": "get_chats"})
        return result.get("chats", [])

    async def _send_action(self, cmd: Dict) -> Dict:
        """Send action to Node.js process via stdin."""
        if not self.process or self.process.poll() is not None:
            return {"success": False, "error": "WhatsApp not running"}

        try:
            self.process.stdin.write(json.dumps(cmd) + "\n")
            self.process.stdin.flush()

            # Wait for response
            for _ in range(50):  # 5 seconds max
                ready = select.select([self.process.stdout], [], [], 0.1)
                if ready[0]:
                    line = self.process.stdout.readline().decode().strip()
                    if line:
                        try:
                            msg = json.loads(line)
                            if msg.get("type") == "result":
                                return msg.get("data", {})
                        except:
                            pass
            return {"success": False, "error": "Response timeout"}
        except Exception as e:
            return {"success": False, "error": str(e)}


# Singleton
whatsapp_simple = WhatsAppSimpleBridge()
