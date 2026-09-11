"""
Social Simple Integration — Personal Instagram & Facebook via browser
======================================================================
No API keys. One Node.js (puppeteer) process manages both platforms with
dedicated Chrome profiles — manual login once, session persists.

Protocol identical to whatsapp_simple_bridge (JSON lines over stdio).
"""
import os
import json
import asyncio
from pathlib import Path
from typing import Dict, Optional

VALID_PLATFORMS = ("instagram", "facebook", "youtube")


class SocialSimpleBridge:
    """Bridge to social_simple.js Node.js process (asyncio subprocess)."""

    def __init__(self):
        self.process: Optional[asyncio.subprocess.Process] = None
        self._result_queue: asyncio.Queue = asyncio.Queue()
        self._reader_task: Optional[asyncio.Task] = None
        self._js_file = Path(__file__).parent / "social_simple.js"
        self._root = Path(__file__).parent.parent
        self._logged_in: Dict[str, bool] = {"instagram": False, "facebook": False, "youtube": True}

    @property
    def is_configured(self) -> bool:
        return True  # Browser-based — always available

    def get_status(self) -> Dict:
        profiles = {
            p: (self._root / f".social_profile_{p}").exists() for p in VALID_PLATFORMS
        }
        return {
            "configured": True,
            "running": self.process is not None and self.process.returncode is None,
            "logged_in": self._logged_in,
            "profiles": profiles,
            "note": "No API key needed — browser login once, session persists",
        }

    async def start(self) -> Dict:
        """Start the Node.js process if not running."""
        if self.process and self.process.returncode is None:
            return {"success": True, "message": "Already running"}

        self._result_queue = asyncio.Queue()
        try:
            env = {**os.environ, "NODE_PATH": str(self._root / "node_modules")}
            self.process = await asyncio.create_subprocess_exec(
                "node", str(self._js_file),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                stdin=asyncio.subprocess.PIPE,
                cwd=str(self._root),
                env=env,
                limit=10 * 1024 * 1024,
            )
            self._reader_task = asyncio.create_task(self._read_output())

            await asyncio.sleep(2)
            if self.process.returncode is not None:
                stderr = (await self.process.stderr.read()).decode()
                return {"success": False, "error": f"Process died: {stderr.strip()[:300]}"}

            return {"success": True, "message": "Social bridge started"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def _read_output(self):
        """Read JSON lines from Node.js stdout into the result queue."""
        try:
            while self.process and self.process.returncode is None:
                line = await self.process.stdout.readline()
                if not line:
                    break
                try:
                    msg = json.loads(line.decode().strip())
                    if msg.get("type") == "result":
                        data = msg.get("data", {})
                        # Track login state per platform
                        if isinstance(data, dict) and "logged_in" in data:
                            self._logged_in[data.get("platform", "")] = bool(data.get("logged_in"))
                        await self._result_queue.put(data)
                except json.JSONDecodeError:
                    pass
        except asyncio.CancelledError:
            pass
        except Exception as e:
            print(f"[Social Bridge Reader Error]: {e}")

    async def _ensure_running(self) -> bool:
        if not self.process or self.process.returncode is not None:
            res = await self.start()
            return res.get("success", False)
        return True

    async def stop(self) -> Dict:
        """Stop the Node process (closes both platform browsers)."""
        if self.process:
            try:
                self.process.terminate()
                await asyncio.wait_for(self.process.wait(), timeout=5)
            except (asyncio.TimeoutError, ProcessLookupError):
                try:
                    self.process.kill()
                except ProcessLookupError:
                    pass
            self.process = None
            self._logged_in = {"instagram": False, "facebook": False, "youtube": True}
        if self._reader_task:
            self._reader_task.cancel()
            self._reader_task = None
        return {"success": True, "message": "Social bridge stopped"}

    async def _send_action(self, cmd: Dict, timeout: float = 90.0) -> Dict:
        """Send action to Node.js and wait for the result."""
        if not await self._ensure_running():
            return {"success": False, "error": "Could not start social bridge process"}

        try:
            self.process.stdin.write(json.dumps(cmd).encode() + b"\n")
            await self.process.stdin.drain()
            result = await asyncio.wait_for(self._result_queue.get(), timeout=timeout)
            return result
        except asyncio.TimeoutError:
            return {"success": False, "error": "Action timed out (page load slow?)"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ── Public API ─────────────────────────────────────────

    async def login(self, platform: str) -> Dict:
        """Open visible browser for manual login. Session persists."""
        if platform not in VALID_PLATFORMS:
            return {"success": False, "error": f"Invalid platform: {platform}"}
        return await self._send_action({"action": "login", "platform": platform}, timeout=30)

    async def status(self, platform: str) -> Dict:
        if platform not in VALID_PLATFORMS:
            return {"success": False, "error": f"Invalid platform: {platform}"}
        return await self._send_action({"action": "status", "platform": platform}, timeout=30)

    async def stop_platform(self, platform: str) -> Dict:
        if platform not in VALID_PLATFORMS:
            return {"success": False, "error": f"Invalid platform: {platform}"}
        return await self._send_action({"action": "stop", "platform": platform}, timeout=30)

    async def dm(self, platform: str, target: str, message: str) -> Dict:
        """Send DM. Instagram target = username; Facebook target = profile URL or username."""
        if platform not in VALID_PLATFORMS:
            return {"success": False, "error": f"Invalid platform: {platform}"}
        if not target or not message:
            return {"success": False, "error": "Target aur message dono required hain"}
        return await self._send_action(
            {"action": "dm", "platform": platform, "target": target, "message": message}
        )

    async def notifications(self, platform: str) -> Dict:
        if platform not in VALID_PLATFORMS:
            return {"success": False, "error": f"Invalid platform: {platform}"}
        return await self._send_action({"action": "notifications", "platform": platform})

    async def feed(self, platform: str) -> Dict:
        if platform not in VALID_PLATFORMS:
            return {"success": False, "error": f"Invalid platform: {platform}"}
        return await self._send_action({"action": "feed", "platform": platform})

    # ── YouTube (no login needed) ───────────────────────────

    async def yt_play(self, query: str) -> Dict:
        """Search YouTube and play the first result."""
        if not query:
            return {"success": False, "error": "Search query required"}
        return await self._send_action({"action": "play", "platform": "youtube", "query": query})

    async def yt_search(self, query: str) -> Dict:
        """Search YouTube — return top results without playing."""
        if not query:
            return {"success": False, "error": "Search query required"}
        return await self._send_action({"action": "search", "platform": "youtube", "query": query})

    async def yt_control(self, control: str) -> Dict:
        """Control playback: play, pause, toggle, next, previous, volume_up, volume_down, mute, fullscreen."""
        valid = ("play", "pause", "toggle", "next", "previous", "volume_up", "volume_down", "mute", "fullscreen")
        if control not in valid:
            return {"success": False, "error": f"Invalid control: {control}. Valid: {', '.join(valid)}"}
        return await self._send_action({"action": "control", "platform": "youtube", "control": control})

    async def yt_now_playing(self) -> Dict:
        """Get currently playing video info."""
        return await self._send_action({"action": "now_playing", "platform": "youtube"})


# Singleton
social_simple = SocialSimpleBridge()
