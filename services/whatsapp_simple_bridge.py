"""
WhatsApp Simple Integration — Node.js bridge
Uses whatsapp-web.js for QR-based connection (like WhatsApp Web)
Async I/O — no blocking select calls.
"""
import os
import json
import asyncio
from typing import Optional, Dict, List
from pathlib import Path


class WhatsAppSimpleBridge:
    """Bridge to whatsapp-web.js Node.js process using asyncio subprocess."""

    def __init__(self):
        self.process: Optional[asyncio.subprocess.Process] = None
        self.connected = False
        self.qr = None
        self.contacts = []
        self._js_file = Path(__file__).parent / "whatsapp_simple.js"
        self._auth_dir = Path(__file__).parent.parent / ".wwebjs_auth"
        self._reader_task: Optional[asyncio.Task] = None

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
        if self.process and self.process.returncode is None:
            return {"success": True, "message": "Already running"}

        try:
            env = {**os.environ, "NODE_PATH": str(Path(__file__).parent.parent / "node_modules")}
            self.process = await asyncio.create_subprocess_exec(
                "node", str(self._js_file),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                stdin=asyncio.subprocess.PIPE,
                cwd=str(Path(__file__).parent.parent),
                env=env
            )

            self._reader_task = asyncio.create_task(self._read_output())

            await asyncio.sleep(3)

            if self.process.returncode is not None:
                stderr = (await self.process.stderr.read()).decode()
                return {"success": False, "error": f"Process died: {stderr[:300]}"}

            return {"success": True, "message": "WhatsApp Web started — scan QR code"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def _read_output(self):
        """Read JSON lines from Node.js process stdout."""
        try:
            while self.process and self.process.returncode is None:
                line = await self.process.stdout.readline()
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
                    elif msg_type == "authenticated":
                        pass
                    elif msg_type == "error":
                        pass
                except json.JSONDecodeError:
                    pass
        except asyncio.CancelledError:
            pass
        except Exception:
            pass

    async def stop(self) -> Dict:
        """Stop the WhatsApp process."""
        if self.process:
            try:
                self.process.stdin.write(json.dumps({"action": "stop"}).encode() + b"\n")
                await self.process.stdin.drain()
                await asyncio.sleep(1)
            except Exception:
                pass
            try:
                if self.process.returncode is None:
                    self.process.terminate()
                    await asyncio.wait_for(self.process.wait(), timeout=5)
            except (asyncio.TimeoutError, ProcessLookupError):
                try:
                    self.process.kill()
                except ProcessLookupError:
                    pass
            self.process = None
            self.connected = False
            self.qr = None
            if self._reader_task:
                self._reader_task.cancel()
                self._reader_task = None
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
        """Send action to Node.js process via stdin and wait for result line."""
        if not self.process or self.process.returncode is not None:
            return {"success": False, "error": "WhatsApp not running"}

        try:
            self.process.stdin.write(json.dumps(cmd).encode() + b"\n")
            await self.process.stdin.drain()

            try:
                line = await asyncio.wait_for(self.process.stdout.readline(), timeout=10)
                if line:
                    msg = json.loads(line.decode().strip())
                    if msg.get("type") == "result":
                        return msg.get("data", {})
            except asyncio.TimeoutError:
                pass
            return {"success": False, "error": "Response timeout"}
        except Exception as e:
            return {"success": False, "error": str(e)}


# Singleton
whatsapp_simple = WhatsAppSimpleBridge()
