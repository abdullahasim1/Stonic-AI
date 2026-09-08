"""
Network Bridge — Remote Phone Control Service

Handles 3 connection layers:
1. Same WiFi: ADB TCP/IP (direct, fast)
2. Different Networks: Tailscale VPN (secure, free)
3. Emergency: Telegram Bridge (already exists)
"""

import subprocess
import time
import re
import os
import json
import asyncio
from typing import Dict, List, Optional, Any
from pathlib import Path
from datetime import datetime


class NetworkBridge:
    """
    Unified phone connection manager supporting multiple network modes.
    Auto-detects best available connection method.
    """

    def __init__(self):
        self._connected = False
        self._connection_mode = None  # "usb", "wifi", "tailscale", "telegram"
        self._phone_ip = None
        self._last_status_check = 0
        self._reconnect_attempts = 0
        self._max_reconnect_attempts = 5
        self._auto_reconnect = True
        self._connection_history: List[Dict] = []
        self._config_path = Path(__file__).parent.parent / "data" / "phone_connection.json"
        self._load_config()

    def _load_config(self):
        """Load saved connection config."""
        try:
            if self._config_path.exists():
                with open(self._config_path) as f:
                    config = json.load(f)
                    self._phone_ip = config.get("phone_ip")
                    self._connection_mode = config.get("connection_mode")
                    self._auto_reconnect = config.get("auto_reconnect", True)
        except Exception:
            pass

    def _save_config(self):
        """Save connection config for persistence."""
        try:
            self._config_path.parent.mkdir(exist_ok=True)
            with open(self._config_path, "w") as f:
                json.dump({
                    "phone_ip": self._phone_ip,
                    "connection_mode": self._connection_mode,
                    "auto_reconnect": self._auto_reconnect,
                    "last_connected": time.time() if self._connected else 0,
                }, f, indent=2)
        except Exception:
            pass

    # ==========================================
    # CONNECTION METHODS
    # ==========================================

    def connect_usb(self) -> Dict:
        """Connect via USB cable (original method)."""
        try:
            result = self._run_adb("devices")
            if result["success"]:
                devices = [l for l in result["output"].splitlines()[1:] if l.strip()]
                if devices:
                    self._connected = True
                    self._connection_mode = "usb"
                    self._reconnect_attempts = 0
                    self._save_config()
                    self._log_connection("usb", "connected")
                    return {"success": True, "mode": "usb", "devices": devices}
            return {"success": False, "output": "No USB device found. Connect phone via USB and enable USB debugging."}
        except Exception as e:
            return {"success": False, "output": str(e)}

    def connect_wifi(self, phone_ip: str = None, port: int = 5555) -> Dict:
        """Connect via WiFi (ADB TCP/IP) — requires same network."""
        try:
            # Auto-discover phone IP if not provided
            if not phone_ip:
                phone_ip = self._auto_discover_phone()
                if not phone_ip:
                    return {"success": False, "output": "Could not auto-discover phone IP. Provide IP manually."}

            # First enable TCP mode via USB if connected
            usb_check = self._run_adb("devices")
            if usb_check["success"]:
                devices = [l for l in usb_check["output"].splitlines()[1:] if l.strip() and "device" in l]
                if devices:
                    self._run_adb(f"tcpip {port}")
                    time.sleep(2)

            # Connect via WiFi
            result = self._run_adb(f"connect {phone_ip}:{port}")
            if result["success"] and ("connected" in result["output"].lower() or "already" in result["output"].lower()):
                self._connected = True
                self._connection_mode = "wifi"
                self._phone_ip = phone_ip
                self._reconnect_attempts = 0
                self._save_config()
                self._log_connection("wifi", f"connected to {phone_ip}:{port}")
                return {"success": True, "mode": "wifi", "ip": phone_ip, "port": port}
            else:
                return {"success": False, "output": f"WiFi connection failed: {result['output']}"}
        except Exception as e:
            return {"success": False, "output": str(e)}

    def connect_tailscale(self) -> Dict:
        """Connect via Tailscale VPN — works across different networks."""
        try:
            # Check if tailscale is installed
            tailscale_path = self._find_tailscale()
            if not tailscale_path:
                return {"success": False, "output": "Tailscale not installed. Install: https://tailscale.com/download"}

            # Get tailscale status
            status = subprocess.run(
                [tailscale_path, "status"],
                capture_output=True, text=True, timeout=10
            )
            if status.returncode != 0:
                return {"success": False, "output": f"Tailscale not running: {status.stderr}"}

            # Find phone's tailscale IP
            phone_ip = self._find_tailscale_phone_ip(status.stdout)
            if not phone_ip:
                return {"success": False, "output": "Phone not found in Tailscale network. Install Tailscale on phone first."}

            # Connect ADB via tailscale IP
            result = self._run_adb(f"connect {phone_ip}:5555")
            if result["success"] and "connected" in result["output"].lower():
                self._connected = True
                self._connection_mode = "tailscale"
                self._phone_ip = phone_ip
                self._reconnect_attempts = 0
                self._save_config()
                self._log_connection("tailscale", f"connected to {phone_ip} via VPN")
                return {"success": True, "mode": "tailscale", "ip": phone_ip}
            else:
                # Try enabling ADB over TCP via tailscale
                return {"success": False, "output": f"Tailscale ADB connection failed: {result['output']}. Ensure ADB is enabled on phone."}
        except Exception as e:
            return {"success": False, "output": str(e)}

    def connect_auto(self) -> Dict:
        """Auto-detect best connection method and connect."""
        # 1. Try USB first
        usb = self.connect_usb()
        if usb["success"]:
            return usb

        # 2. Try WiFi (same network)
        wifi = self.connect_wifi()
        if wifi["success"]:
            return wifi

        # 3. Try Tailscale (different networks)
        tailscale = self.connect_tailscale()
        if tailscale["success"]:
            return tailscale

        return {"success": False, "output": "No connection method available. Connect via USB, WiFi, or Tailscale."}

    def disconnect(self) -> Dict:
        """Disconnect from phone."""
        try:
            if self._phone_ip:
                self._run_adb(f"disconnect {self._phone_ip}")
            self._connected = False
            self._connection_mode = None
            self._save_config()
            self._log_connection("disconnect", "disconnected")
            return {"success": True}
        except Exception as e:
            return {"success": False, "output": str(e)}

    # ==========================================
    # PHONE STATUS
    # ==========================================

    def get_phone_status(self) -> Dict:
        """Get comprehensive phone status."""
        if not self._is_connected():
            return {"connected": False, "output": "Phone not connected"}

        status = {
            "connected": True,
            "mode": self._connection_mode,
            "ip": self._phone_ip,
        }

        # Battery
        battery = self._get_battery_status()
        status["battery"] = battery

        # WiFi
        wifi = self._get_wifi_info()
        status["wifi"] = wifi

        # Storage
        storage = self._get_storage_info()
        status["storage"] = storage

        # Screen state
        screen = self._get_screen_state()
        status["screen"] = screen

        # Signal strength
        signal = self._get_signal_strength()
        status["signal"] = signal

        # Phone model
        model = self._get_phone_model()
        status["model"] = model

        # Android version
        android = self._get_android_version()
        status["android_version"] = android

        self._last_status_check = time.time()
        return status

    def _get_battery_status(self) -> Dict:
        """Get battery level and charging status."""
        try:
            result = self._run_adb("shell dumpsys battery")
            if result["success"]:
                level = re.search(r"level:\s*(\d+)", result["output"])
                charging = re.search(r"status:\s*(\d+)", result["output"])
                return {
                    "level": int(level.group(1)) if level else -1,
                    "charging": charging.group(1) in ("2", "5") if charging else False,
                    "charging_text": "Charging" if charging and charging.group(1) in ("2", "5") else "Not Charging"
                }
        except Exception:
            pass
        return {"level": -1, "charging": False, "charging_text": "Unknown"}

    def _get_wifi_info(self) -> Dict:
        """Get WiFi connection info."""
        try:
            result = self._run_adb("shell dumpsys wifi | grep 'mWifiInfo'")
            if result["success"] and "SSID" in result["output"]:
                ssid = re.search(r"SSID:\s*\"?([^\"]+)\"?", result["output"])
                rssi = re.search(r"RSSI:\s*(-?\d+)", result["output"])
                return {
                    "connected": True,
                    "ssid": ssid.group(1) if ssid else "Unknown",
                    "signal_dbm": int(rssi.group(1)) if rssi else 0,
                    "signal_percent": self._dbm_to_percent(int(rssi.group(1))) if rssi else 0,
                }
        except Exception:
            pass
        return {"connected": False, "ssid": "Unknown", "signal_dbm": 0, "signal_percent": 0}

    def _get_storage_info(self) -> Dict:
        """Get storage usage."""
        try:
            result = self._run_adb("shell df /data | tail -1")
            if result["success"]:
                parts = result["output"].split()
                if len(parts) >= 4:
                    total = int(parts[1]) * 1024  # KB to bytes
                    used = int(parts[2]) * 1024
                    free = int(parts[3]) * 1024
                    return {
                        "total_gb": round(total / (1024**3), 1),
                        "used_gb": round(used / (1024**3), 1),
                        "free_gb": round(free / (1024**3), 1),
                        "percent_used": round(used / total * 100, 1) if total > 0 else 0,
                    }
        except Exception:
            pass
        return {"total_gb": 0, "used_gb": 0, "free_gb": 0, "percent_used": 0}

    def _get_screen_state(self) -> Dict:
        """Get screen on/off state."""
        try:
            result = self._run_adb("shell dumpsys power | grep 'mHolding'")
            if result["success"]:
                screen_on = "mHoldingDisplaySuspendBlocker=true" in result["output"]
                return {"on": screen_on, "state": "On" if screen_on else "Off"}
        except Exception:
            pass
        return {"on": False, "state": "Unknown"}

    def _get_signal_strength(self) -> Dict:
        """Get cellular signal strength."""
        try:
            result = self._run_adb("shell dumpsys telephony.registry | grep 'mSignalStrength'")
            if result["success"]:
                level = re.search(r"Level:\s*(\d+)", result["output"])
                return {
                    "level": int(level.group(1)) if level else -1,
                    "bars": "█" * int(level.group(1)) if level else "?"
                }
        except Exception:
            pass
        return {"level": -1, "bars": "?"}

    def _get_phone_model(self) -> str:
        """Get phone model name."""
        try:
            result = self._run_adb("shell getprop ro.product.model")
            if result["success"]:
                return result["output"].strip()
        except Exception:
            pass
        return "Unknown"

    def _get_android_version(self) -> str:
        """Get Android version."""
        try:
            result = self._run_adb("shell getprop ro.build.version.release")
            if result["success"]:
                return result["output"].strip()
        except Exception:
            pass
        return "Unknown"

    # ==========================================
    # REMOTE COMMANDS
    # ==========================================

    def remote_shell(self, command: str) -> Dict:
        """Execute a shell command on the phone."""
        if not self._is_connected():
            return {"success": False, "output": "Phone not connected"}
        return self._run_adb(f"shell {command}")

    def remote_tap(self, x_pct: float, y_pct: float) -> Dict:
        """Tap at percentage coordinates on phone screen."""
        if not self._is_connected():
            return {"success": False, "output": "Phone not connected"}
        try:
            size = self._run_adb("shell wm size")
            if size["success"]:
                match = re.search(r"(\d+)x(\d+)", size["output"])
                if match:
                    w, h = int(match.group(1)), int(match.group(2))
                    x, y = int(w * x_pct), int(h * y_pct)
                    return self._run_adb(f"shell input tap {x} {y}")
        except Exception:
            pass
        return {"success": False, "output": "Could not determine screen size"}

    def remote_swipe(self, x1: float, y1: float, x2: float, y2: float, duration_ms: int = 300) -> Dict:
        """Swipe from (x1,y1) to (x2,y2) at percentage coordinates."""
        if not self._is_connected():
            return {"success": False, "output": "Phone not connected"}
        try:
            size = self._run_adb("shell wm size")
            if size["success"]:
                match = re.search(r"(\d+)x(\d+)", size["output"])
                if match:
                    w, h = int(match.group(1)), int(match.group(2))
                    sx, sy = int(w * x1), int(h * y1)
                    ex, ey = int(w * x2), int(h * y2)
                    return self._run_adb(f"shell input swipe {sx} {sy} {ex} {ey} {duration_ms}")
        except Exception:
            pass
        return {"success": False, "output": "Could not determine screen size"}

    def remote_type(self, text: str) -> Dict:
        """Type text on the phone."""
        if not self._is_connected():
            return {"success": False, "output": "Phone not connected"}
        # URL encode for shell safety
        encoded = text.replace(" ", "%s").replace("'", "\\'")
        return self._run_adb(f"shell input text '{encoded}'")

    def remote_key(self, keycode: str) -> Dict:
        """Send a key event (BACK, HOME, MENU, VOLUME_UP, etc.)."""
        if not self._is_connected():
            return {"success": False, "output": "Phone not connected"}
        key_map = {
            "back": "4", "home": "3", "menu": "82",
            "volume_up": "24", "volume_down": "25",
            "power": "26", "enter": "66",
            "tab": "61", "delete": "67",
        }
        code = key_map.get(keycode.lower(), keycode)
        return self._run_adb(f"shell input keyevent {code}")

    def capture_screenshot(self) -> Dict:
        """Capture phone screenshot."""
        if not self._is_connected():
            return {"success": False, "output": "Phone not connected"}
        try:
            result = self._run_adb("exec-out screencap -p")
            if result["success"] and result.get("output"):
                import base64
                # Output is binary PNG data
                return {"success": True, "frame": f"data:image/png;base64,{result['output']}"}
        except Exception:
            pass
        return {"success": False, "output": "Screenshot failed"}

    def get_notifications(self, limit: int = 10) -> Dict:
        """Read recent notifications."""
        if not self._is_connected():
            return {"success": False, "output": "Phone not connected"}
        try:
            result = self._run_adb("shell dumpsys notification --noredact")
            if result["success"]:
                notifs = []
                for line in result["output"].splitlines():
                    if "tickerText=" in line or "android.title=" in line:
                        clean = line.strip()[:120]
                        if clean and clean not in notifs:
                            notifs.append(clean)
                    if len(notifs) >= limit:
                        break
                return {"success": True, "notifications": notifs}
        except Exception:
            pass
        return {"success": True, "notifications": []}

    def send_notification(self, title: str, message: str) -> Dict:
        """Send a notification to the phone."""
        if not self._is_connected():
            return {"success": False, "output": "Phone not connected"}
        cmd = f'notification add --title "{title}" --message "{message}"'
        return self._run_adb(f"shell {cmd}")

    # ==========================================
    # AUTO-DISCOVERY & RECONNECT
    # ==========================================

    def _auto_discover_phone(self) -> Optional[str]:
        """Auto-discover phone IP on the local network."""
        try:
            # Method 1: Check ARP table
            result = subprocess.run("arp -a", shell=True, capture_output=True, text=True, timeout=5)
            if result["success"]:
                # Look for common phone MAC prefixes
                phone_prefixes = ["android", "samsung", "huawei", "xiaomi", "oneplus", "pixel"]
                for line in result["stdout"].splitlines():
                    if any(p in line.lower() for p in phone_prefixes):
                        ip_match = re.search(r"\((\d+\.\d+\.\d+\.\d+)\)", line)
                        if ip_match:
                            return ip_match.group(1)

            # Method 2: Scan common ADB port
            import socket
            hostname = socket.gethostname()
            local_ip = socket.gethostbyname(hostname)
            subnet = ".".join(local_ip.split(".")[:3])
            for i in range(1, 255):
                ip = f"{subnet}.{i}"
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(0.1)
                if sock.connect_ex((ip, 5555)) == 0:
                    sock.close()
                    return ip
                sock.close()

        except Exception:
            pass
        return None

    def _find_tailscale(self) -> Optional[str]:
        """Find tailscale binary."""
        paths = [
            "/usr/bin/tailscale",
            "/usr/local/bin/tailscale",
            "/snap/bin/tailscale",
            os.path.expanduser("~/tailscale"),
        ]
        for p in paths:
            if os.path.exists(p):
                return p
        # Try PATH
        try:
            result = subprocess.run("which tailscale", shell=True, capture_output=True, text=True, timeout=5)
            if result["success"] and result["stdout"].strip():
                return result["stdout"].strip()
        except Exception:
            pass
        return None

    def _find_tailscale_phone_ip(self, status_output: str) -> Optional[str]:
        """Extract phone's Tailscale IP from status output."""
        for line in status_output.splitlines():
            # Look for phone-like hostname
            if any(name in line.lower() for name in ["android", "phone", "pixel", "samsung", "oneplus"]):
                ip_match = re.search(r"(\d+\.\d+\.\d+\.\d+)", line)
                if ip_match:
                    return ip_match.group(1)
        return None

    def _is_connected(self) -> bool:
        """Check if still connected, attempt reconnect if enabled."""
        if not self._connected:
            return False
        # Quick check
        result = self._run_adb("get-state")
        if result["success"] and "device" in result["output"]:
            self._reconnect_attempts = 0
            return True
        # Connection lost
        if self._auto_reconnect and self._reconnect_attempts < self._max_reconnect_attempts:
            self._reconnect_attempts += 1
            time.sleep(1)
            return self._try_reconnect()
        return False

    def _try_reconnect(self) -> bool:
        """Attempt to reconnect using last known method."""
        if self._connection_mode == "wifi" and self._phone_ip:
            result = self._run_adb(f"connect {self._phone_ip}:5555")
            if result["success"] and "connected" in result["output"].lower():
                return True
        elif self._connection_mode == "tailscale" and self._phone_ip:
            result = self._run_adb(f"connect {self._phone_ip}:5555")
            if result["success"] and "connected" in result["output"].lower():
                return True
        return False

    # ==========================================
    # HELPERS
    # ==========================================

    def _run_adb(self, cmd: str) -> Dict:
        """Run an ADB command."""
        try:
            result = subprocess.run(
                f"adb {cmd}",
                shell=True, capture_output=True, text=True, timeout=15
            )
            if result.returncode == 0:
                return {"success": True, "output": result.stdout.strip()}
            else:
                return {"success": False, "output": result.stderr.strip() or result.stdout.strip()}
        except subprocess.TimeoutExpired:
            return {"success": False, "output": "ADB command timed out"}
        except Exception as e:
            return {"success": False, "output": str(e)}

    @staticmethod
    def _dbm_to_percent(dbm: int) -> int:
        """Convert signal strength from dBm to percentage."""
        if dbm >= -50:
            return 100
        elif dbm >= -60:
            return 85
        elif dbm >= -70:
            return 70
        elif dbm >= -80:
            return 55
        elif dbm >= -90:
            return 40
        elif dbm >= -100:
            return 25
        else:
            return 10

    def _log_connection(self, mode: str, event: str):
        """Log connection events."""
        self._connection_history.append({
            "mode": mode,
            "event": event,
            "timestamp": time.time(),
            "time": datetime.now().isoformat(),
        })
        # Keep last 50 events
        if len(self._connection_history) > 50:
            self._connection_history = self._connection_history[-50:]

    def get_status(self) -> Dict:
        """Get bridge status."""
        return {
            "connected": self._connected,
            "mode": self._connection_mode,
            "phone_ip": self._phone_ip,
            "auto_reconnect": self._auto_reconnect,
            "reconnect_attempts": self._reconnect_attempts,
            "last_status_check": self._last_status_check,
            "connection_history": self._connection_history[-10:],
        }

    def get_connection_methods(self) -> List[Dict]:
        """Get available connection methods and their status."""
        methods = []

        # USB
        usb_check = self._run_adb("devices")
        usb_available = usb_check["success"] and "device" in usb_check.get("output", "")
        methods.append({
            "name": "USB",
            "mode": "usb",
            "available": usb_available,
            "description": "Direct USB cable connection",
            "requires": "USB cable + USB debugging enabled",
        })

        # WiFi
        methods.append({
            "name": "WiFi (Same Network)",
            "mode": "wifi",
            "available": True,
            "description": "ADB over WiFi — same network only",
            "requires": "Phone and PC on same WiFi, initial USB setup needed",
        })

        # Tailscale
        tailscale = self._find_tailscale()
        methods.append({
            "name": "Tailscale VPN",
            "mode": "tailscale",
            "available": tailscale is not None,
            "description": "Encrypted VPN tunnel — works anywhere",
            "requires": "Tailscale installed on both devices",
        })

        # Telegram
        tg_token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
        methods.append({
            "name": "Telegram Bridge",
            "mode": "telegram",
            "available": bool(tg_token),
            "description": "Control via Telegram messages",
            "requires": "Telegram bot token configured",
        })

        return methods


# Singleton instance
network_bridge = NetworkBridge()
