"""
WhatsApp Simple Integration — Node.js bridge
Uses whatsapp-web.js for QR-based connection (like WhatsApp Web)
Async I/O — result-based communication via asyncio.Queue.
Supports real-time incoming message callbacks, contact search, and context-aware replies.
"""
import os
import re
import json
import asyncio
from typing import Optional, Dict, List, Callable, Any
from pathlib import Path


class WhatsAppSimpleBridge:
    """Bridge to whatsapp-web.js Node.js process using asyncio subprocess."""

    def __init__(self):
        self.process: Optional[asyncio.subprocess.Process] = None
        self.connected = False
        self.qr = None
        self.contacts: List[Dict] = []
        self._contacts_cache: List[Dict] = []
        self._last_sender: Optional[Dict] = None
        self._message_callbacks: List[Callable] = []
        self._js_file = Path(__file__).parent / "whatsapp_simple.js"
        self._auth_dir = Path(__file__).parent.parent / ".wwebjs_auth"
        self._reader_task: Optional[asyncio.Task] = None
        self._result_queue: asyncio.Queue = asyncio.Queue()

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
            "last_sender": self._last_sender.get("sender_name") if self._last_sender else None,
            "note": "No API key needed — scan QR code from phone"
        }

    def on_message(self, callback: Callable):
        """Register a callback for incoming messages."""
        if callback not in self._message_callbacks:
            self._message_callbacks.append(callback)

    def get_last_sender(self) -> Optional[Dict]:
        """Get info about the most recent incoming message sender."""
        return self._last_sender

    async def start(self) -> Dict:
        """Start the WhatsApp Web.js process."""
        if self.process and self.process.returncode is None:
            return {"success": True, "message": "Already running"}

        self._result_queue = asyncio.Queue()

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
        """Read JSON lines from Node.js stdout. Route results to queue, events to state & callbacks."""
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
                        # Auto-fetch contacts in background
                        asyncio.create_task(self.get_contacts())
                    elif msg_type == "disconnected":
                        self.connected = False
                    elif msg_type == "message":
                        data = msg.get("data", {})
                        if data and not data.get("is_group"):
                            self._last_sender = data

                        # Dispatch to registered callbacks
                        for cb in list(self._message_callbacks):
                            try:
                                if asyncio.iscoroutinefunction(cb):
                                    asyncio.create_task(cb(data))
                                else:
                                    cb(data)
                            except Exception as cb_err:
                                print(f"[WhatsApp Incoming Callback Notice]: {cb_err}")
                    elif msg_type == "result":
                        await self._result_queue.put(msg.get("data", {}))
                except json.JSONDecodeError:
                    pass
        except asyncio.CancelledError:
            pass
        except Exception as e:
            print(f"[WhatsApp Reader Error]: {e}")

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
        """Send a message via WhatsApp Web."""
        return await self._send_action({"action": "send_message", "phone": phone, "message": message})

    async def get_contacts(self) -> List[Dict]:
        """Get WhatsApp contacts and cache them."""
        result = await self._send_action({"action": "get_contacts"})
        contacts = result.get("contacts", [])
        if contacts:
            self.contacts = contacts
            self._contacts_cache = contacts
        return contacts

    async def get_chats(self) -> List[Dict]:
        """Get recent chats."""
        result = await self._send_action({"action": "get_chats"})
        return result.get("chats", [])

    async def find_contact(self, query: str) -> Optional[Dict]:
        """Search contacts by name, pushname, or phone number."""
        if not query:
            return None

        clean_q = query.strip().lower()
        if not self._contacts_cache:
            await self.get_contacts()

        # 1. Exact match on name or number
        for c in self._contacts_cache:
            name = (c.get("name") or "").lower()
            push = (c.get("pushname") or "").lower()
            num = (c.get("number") or "")
            if clean_q == name or clean_q == push or clean_q == num:
                return c

        # 2. Substring match on name
        for c in self._contacts_cache:
            name = (c.get("name") or "").lower()
            push = (c.get("pushname") or "").lower()
            if clean_q in name or clean_q in push:
                return c

        return None

    async def send_to_contact_or_number(self, target: str, message: str) -> Dict:
        """Send message by looking up contact name or formatting phone number."""
        if not target or not message:
            return {"success": False, "error": "Target aur message dono required hain"}

        target_clean = target.strip()

        # Check if it's purely a phone number (e.g. +92300..., 0300..., 92300...)
        digits_only = re.sub(r"[^\d]", "", target_clean)
        is_direct_number = len(digits_only) >= 9 and not any(c.isalpha() for c in target_clean)

        if is_direct_number:
            return await self.send_message(digits_only, message)

        # It's a contact name -> search in contacts
        contact = await self.find_contact(target_clean)
        if contact:
            chat_id = contact.get("id") or contact.get("number")
            name = contact.get("name") or contact.get("pushname") or target_clean
            res = await self.send_message(chat_id, message)
            if res.get("success"):
                res["recipient_name"] = name
            return res

        # Not found in contacts cache, try direct digits if any
        if len(digits_only) >= 7:
            return await self.send_message(digits_only, message)

        return {
            "success": False,
            "error": f"WhatsApp contact '{target_clean}' nahi mila. Kripya pura phone number batayein."
        }

    async def _send_action(self, cmd: Dict) -> Dict:
        """Send action to Node.js and wait for result from queue."""
        if not self.process or self.process.returncode is not None:
            return {"success": False, "error": "WhatsApp not running"}

        try:
            self.process.stdin.write(json.dumps(cmd).encode() + b"\n")
            await self.process.stdin.drain()

            result = await asyncio.wait_for(self._result_queue.get(), timeout=15)
            return result
        except asyncio.TimeoutError:
            return {"success": False, "error": "Response timeout"}
        except Exception as e:
            return {"success": False, "error": str(e)}


# Singleton
whatsapp_simple = WhatsAppSimpleBridge()
