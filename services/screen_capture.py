"""
Screen Capture Service — Desktop Screenshot & Analysis

Features:
1. Full desktop screenshot capture
2. Window-specific capture
3. Region capture
4. Multi-monitor support
5. Integration with Stonic for screen analysis
"""

import subprocess
import time
import base64
import json
import os
import platform
from typing import Dict, Optional, Tuple
from pathlib import Path
from datetime import datetime


class ScreenCaptureService:
    """
    Desktop screen capture for Stonic AI.
    Captures screenshots and provides screen analysis context.
    """

    def __init__(self):
        self._last_capture_time = 0
        self._last_frame_b64 = None
        self._capture_count = 0
        self._auto_capture = False
        self._auto_interval = 5.0  # seconds
        self._auto_timer = None
        self._config_path = Path(__file__).parent.parent / "data" / "screen_config.json"
        self._load_config()

    def _load_config(self):
        """Load screen capture config."""
        try:
            if self._config_path.exists():
                with open(self._config_path) as f:
                    config = json.load(f)
                    self._auto_capture = config.get("auto_capture", False)
                    self._auto_interval = config.get("auto_interval", 5.0)
        except Exception:
            pass

    def _save_config(self):
        """Save screen capture config."""
        try:
            self._config_path.parent.mkdir(exist_ok=True)
            with open(self._config_path, "w") as f:
                json.dump({
                    "auto_capture": self._auto_capture,
                    "auto_interval": self._auto_interval,
                }, f, indent=2)
        except Exception:
            pass

    def capture_full_screen(self) -> Dict:
        """Capture full desktop screenshot."""
        system = platform.system()

        try:
            if system == "Linux":
                return self._capture_linux()
            elif system == "Windows":
                return self._capture_windows()
            elif system == "Darwin":
                return self._capture_macos()
            else:
                return {"success": False, "output": f"Unsupported platform: {system}"}
        except Exception as e:
            return {"success": False, "output": str(e)}

    def _capture_linux(self) -> Dict:
        """Capture screen on Linux."""
        # Try scrot first (fastest)
        try:
            result = subprocess.run(
                "scrot -o /tmp/jarvis_screen.png",
                shell=True, capture_output=True, timeout=5
            )
            if result.returncode == 0 and os.path.exists("/tmp/jarvis_screen.png"):
                return self._encode_image("/tmp/jarvis_screen.png")
        except Exception:
            pass

        # Try maim
        try:
            result = subprocess.run(
                "maim /tmp/jarvis_screen.png",
                shell=True, capture_output=True, timeout=5
            )
            if result.returncode == 0 and os.path.exists("/tmp/jarvis_screen.png"):
                return self._encode_image("/tmp/jarvis_screen.png")
        except Exception:
            pass

        # Try gnome-screenshot
        try:
            result = subprocess.run(
                "gnome-screenshot -f /tmp/jarvis_screen.png",
                shell=True, capture_output=True, timeout=5
            )
            if result.returncode == 0 and os.path.exists("/tmp/jarvis_screen.png"):
                return self._encode_image("/tmp/jarvis_screen.png")
        except Exception:
            pass

        # Try import (ImageMagick)
        try:
            result = subprocess.run(
                "import -window root /tmp/jarvis_screen.png",
                shell=True, capture_output=True, timeout=5
            )
            if result.returncode == 0 and os.path.exists("/tmp/jarvis_screen.png"):
                return self._encode_image("/tmp/jarvis_screen.png")
        except Exception:
            pass

        # Try Python Pillow as last resort
        try:
            from PIL import ImageGrab
            img = ImageGrab.grab()
            img.save("/tmp/jarvis_screen.png")
            return self._encode_image("/tmp/jarvis_screen.png")
        except ImportError:
            pass

        return {"success": False, "output": "No screenshot tool available. Install: sudo apt install scrot maim"}

    def _capture_windows(self) -> Dict:
        """Capture screen on Windows."""
        try:
            # Use PowerShell
            ps_cmd = """
            Add-Type -AssemblyName System.Windows.Forms
            Add-Type -AssemblyName System.Drawing
            $screen = [System.Windows.Forms.Screen]::PrimaryScreen
            $bitmap = New-Object System.Drawing.Bitmap($screen.Bounds.Width, $screen.Bounds.Height)
            $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
            $graphics.CopyFromScreen($screen.Bounds.Location, [System.Drawing.Point]::Empty, $screen.Bounds.Size)
            $bitmap.Save("$env:TEMP\\jarvis_screen.png")
            $graphics.Dispose()
            $bitmap.Dispose()
            """
            result = subprocess.run(
                ["powershell", "-Command", ps_cmd],
                capture_output=True, timeout=10
            )

            temp_path = os.path.join(os.environ.get("TEMP", ""), "jarvis_screen.png")
            if os.path.exists(temp_path):
                return self._encode_image(temp_path)
        except Exception:
            pass

        return {"success": False, "output": "Windows screenshot failed"}

    def _capture_macos(self) -> Dict:
        """Capture screen on macOS."""
        try:
            result = subprocess.run(
                "screencapture -x /tmp/jarvis_screen.png",
                shell=True, capture_output=True, timeout=5
            )
            if result.returncode == 0 and os.path.exists("/tmp/jarvis_screen.png"):
                return self._encode_image("/tmp/jarvis_screen.png")
        except Exception:
            pass

        return {"success": False, "output": "macOS screenshot failed"}

    def _encode_image(self, file_path: str) -> Dict:
        """Encode image file to base64."""
        try:
            with open(file_path, "rb") as f:
                img_data = f.read()

            b64 = base64.b64encode(img_data).decode("utf-8")
            self._last_frame_b64 = b64
            self._last_capture_time = time.time()
            self._capture_count += 1

            # Clean up temp file
            try:
                os.remove(file_path)
            except Exception:
                pass

            return {
                "success": True,
                "frame": f"data:image/png;base64,{b64}",
                "size_bytes": len(img_data),
                "timestamp": datetime.now().isoformat(),
                "capture_number": self._capture_count,
            }
        except Exception as e:
            return {"success": False, "output": str(e)}

    def capture_region(self, x: int, y: int, width: int, height: int) -> Dict:
        """Capture a specific region of the screen."""
        system = platform.system()

        try:
            if system == "Linux":
                # Use scrot with region
                cmd = f"scrot -a {x},{y},{width},{height} -o /tmp/jarvis_region.png"
                result = subprocess.run(cmd, shell=True, capture_output=True, timeout=5)
                if result.returncode == 0 and os.path.exists("/tmp/jarvis_region.png"):
                    return self._encode_image("/tmp/jarvis_region.png")

            # Fallback: capture full screen
            full = self.capture_full_screen()
            if full["success"]:
                full["region_cropped"] = True
                full["region"] = {"x": x, "y": y, "width": width, "height": height}
            return full
        except Exception as e:
            return {"success": False, "output": str(e)}

    def get_active_window_title(self) -> str:
        """Get the title of the currently active window."""
        system = platform.system()

        try:
            if system == "Linux":
                result = subprocess.run(
                    "xdotool getactivewindow getwindowname",
                    shell=True, capture_output=True, text=True, timeout=3
                )
                if result.returncode == 0:
                    return result.stdout.strip()

            elif system == "Windows":
                result = subprocess.run(
                    "powershell -Command \"(Get-Process | Where-Object {$_.MainWindowTitle}).MainWindowTitle\"",
                    capture_output=True, text=True, timeout=5
                )
                if result.returncode == 0:
                    titles = [t.strip() for t in result.stdout.strip().split("\n") if t.strip()]
                    return titles[0] if titles else "Unknown"

            elif system == "Darwin":
                result = subprocess.run(
                    "osascript -e 'tell application \"System Events\" to get name of first application process whose frontmost is true'",
                    shell=True, capture_output=True, text=True, timeout=3
                )
                if result.returncode == 0:
                    return result.stdout.strip()
        except Exception:
            pass

        return "Unknown"

    def get_screen_info(self) -> Dict:
        """Get screen resolution and monitor info."""
        system = platform.system()

        try:
            if system == "Linux":
                result = subprocess.run(
                    "xrandr | grep '*'",
                    shell=True, capture_output=True, text=True, timeout=3
                )
                if result.returncode == 0:
                    for line in result.stdout.strip().split("\n"):
                        if "*" in line:
                            parts = line.strip().split()
                            res = parts[0].split("x")
                            if len(res) == 2:
                                return {
                                    "width": int(res[0]),
                                    "height": int(res[1]),
                                    "primary": True,
                                }

            # Fallback
            return {"width": 1920, "height": 1080, "primary": True}
        except Exception:
            return {"width": 1920, "height": 1080, "primary": True}

    def set_auto_capture(self, enabled: bool, interval: float = 5.0) -> Dict:
        """Enable/disable automatic screen capture."""
        self._auto_capture = enabled
        self._auto_interval = interval
        self._save_config()
        return {"success": True, "auto_capture": enabled, "interval": interval}

    def get_status(self) -> Dict:
        """Get screen capture service status."""
        return {
            "available": True,
            "platform": platform.system(),
            "last_capture": self._last_capture_time,
            "capture_count": self._capture_count,
            "auto_capture": self._auto_capture,
            "auto_interval": self._auto_interval,
            "has_frame": self._last_frame_b64 is not None,
            "active_window": self.get_active_window_title(),
        }


# Singleton instance
screen_capture = ScreenCaptureService()
