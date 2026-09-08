"""
Screen Mirror — Remote Phone Screen Streaming

Supports:
1. ADB screencap (snapshot mode)
2. scrcpy (real-time streaming)
3. WebSocket-based live feed
"""

import subprocess
import time
import base64
import json
import os
from typing import Dict, Optional
from pathlib import Path


class ScreenMirror:
    """
    Stream phone screen to desktop via scrcpy or ADB screencap.
    """

    def __init__(self):
        self._streaming = False
        self._scrcpy_process = None
        self._scrcpy_path = None
        self._find_scrcpy()

    def _find_scrcpy(self):
        """Find scrcpy binary."""
        paths = [
            "/usr/bin/scrcpy",
            "/usr/local/bin/scrcpy",
            "/snap/bin/scrcpy",
            os.path.expanduser("~/scrcpy"),
        ]
        for p in paths:
            if os.path.exists(p):
                self._scrcpy_path = p
                return
        try:
            result = subprocess.run("which scrcpy", shell=True, capture_output=True, text=True, timeout=5)
            if result.returncode == 0 and result.stdout.strip():
                self._scrcpy_path = result.stdout.strip()
        except Exception:
            pass

    def is_available(self) -> bool:
        """Check if scrcpy is available."""
        return self._scrcpy_path is not None

    def start_stream(self, quality: str = "medium", max_fps: int = 30) -> Dict:
        """Start scrcpy screen stream."""
        if not self._scrcpy_path:
            return {"success": False, "output": "scrcpy not installed. Install: sudo apt install scrcpy"}
        if self._streaming:
            return {"success": False, "output": "Stream already running"}

        try:
            # Quality presets
            quality_map = {
                "low": {"bitrate": "1M", "resolution": "480"},
                "medium": {"bitrate": "4M", "resolution": "720"},
                "high": {"bitrate": "8M", "resolution": "1080"},
            }
            q = quality_map.get(quality, quality_map["medium"])

            cmd = [
                self._scrcpy_path,
                "--no-window",
                "--bit-rate", q["bitrate"],
                "--max-size", q["resolution"],
                "--max-fps", str(max_fps),
                "--no-audio",
                "--turn-screen-off",
                "--stay-awake",
            ]

            self._scrcpy_process = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE
            )
            self._streaming = True
            time.sleep(2)  # Wait for scrcpy to start

            if self._scrcpy_process.poll() is None:
                return {"success": True, "pid": self._scrcpy_process.pid, "quality": quality}
            else:
                self._streaming = False
                stderr = self._scrcpy_process.stderr.read().decode()
                return {"success": False, "output": f"scrcpy failed to start: {stderr}"}
        except Exception as e:
            self._streaming = False
            return {"success": False, "output": str(e)}

    def stop_stream(self) -> Dict:
        """Stop scrcpy stream."""
        if self._scrcpy_process:
            try:
                self._scrcpy_process.terminate()
                self._scrcpy_process.wait(timeout=5)
            except Exception:
                self._scrcpy_process.kill()
            self._scrcpy_process = None
        self._streaming = False
        return {"success": True}

    def get_snapshot(self) -> Dict:
        """Get a single screenshot (no scrcpy needed)."""
        try:
            result = subprocess.run(
                "adb exec-out screencap -p",
                shell=True, capture_output=True, timeout=5
            )
            if result.returncode == 0 and result.stdout:
                b64 = base64.b64encode(result.stdout).decode("utf-8")
                return {"success": True, "frame": f"data:image/png;base64,{b64}"}
        except Exception as e:
            return {"success": False, "output": str(e)}
        return {"success": False, "output": "Screenshot failed"}

    def get_status(self) -> Dict:
        """Get mirror status."""
        return {
            "streaming": self._streaming,
            "scrcpy_available": self.is_available(),
            "scrcpy_path": self._scrcpy_path,
            "pid": self._scrcpy_process.pid if self._scrcpy_process else None,
        }


# Singleton instance
screen_mirror = ScreenMirror()
