"""
services/desktop_automation.py
==============================
Full Desktop Automation Service — Complete Laptop Control
Allows Stonic to control files, browser, apps, clipboard, screen, and more.
"""

import subprocess
import os
import shutil
import time
import base64
from pathlib import Path
from typing import Dict, List
import psutil

from services.config import config


def _workspace_root() -> "Path":
    """Allowed file-operation root. Configure via JARVIS_WORKSPACE env var."""
    return Path(os.environ.get("JARVIS_WORKSPACE", str(Path.home() / "jarvis-workspace"))).expanduser().resolve()


def _jail(path: str) -> "Path":
    """Resolve *path* and verify it stays inside the allowed workspace.

    Raises ValueError if the resolved path escapes the workspace (path
    traversal / absolute-path attacks). All file operations below go through
    this; the HTTP layer additionally requires API-key auth (see server.py).
    """
    root = _workspace_root()
    resolved = _jail(path)
    try:
        resolved.relative_to(root)
    except ValueError:
        raise ValueError(f"Path escapes allowed workspace ({root}): {path}")
    return resolved


class DesktopAutomation:
    """Complete desktop automation for full laptop control."""

    def __init__(self):
        self.clipboard_history = []
        self.command_history = []

    # ==========================================
    # FILE OPERATIONS
    # ==========================================

    def read_file(self, path: str) -> Dict:
        """Read file contents."""
        try:
            file_path = _jail(path)
            if not file_path.exists():
                return {"success": False, "error": f"File not found: {path}"}
            if file_path.stat().st_size > config.limits.MAX_FILE_READ_SIZE:
                return {"success": False, "error": "File too large (>10MB)"}
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
            return {"success": True, "content": content, "path": str(file_path)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def write_file(self, path: str, content: str, append: bool = False) -> Dict:
        """Write content to file."""
        try:
            file_path = _jail(path)
            file_path.parent.mkdir(parents=True, exist_ok=True)
            mode = "a" if append else "w"
            with open(file_path, mode, encoding="utf-8") as f:
                f.write(content)
            return {"success": True, "path": str(file_path), "size": len(content)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def create_file(self, path: str, content: str = "") -> Dict:
        """Create a new file."""
        return self.write_file(path, content)

    def delete_file(self, path: str) -> Dict:
        """Delete a file or empty directory."""
        try:
            file_path = _jail(path)
            if not file_path.exists():
                return {"success": False, "error": f"Not found: {path}"}
            if file_path.is_dir():
                file_path.rmdir()
            else:
                file_path.unlink()
            return {"success": True, "deleted": str(file_path)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def delete_folder(self, path: str, recursive: bool = True) -> Dict:
        """Delete a folder and all its contents."""
        try:
            folder_path = _jail(path)
            if not folder_path.exists():
                return {"success": False, "error": f"Not found: {path}"}
            if recursive:
                shutil.rmtree(folder_path)
            else:
                folder_path.rmdir()
            return {"success": True, "deleted": str(folder_path)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def move_file(self, source: str, destination: str) -> Dict:
        """Move/rename a file."""
        try:
            src = _jail(source)
            dst = _jail(destination)
            if not src.exists():
                return {"success": False, "error": f"Source not found: {source}"}
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(src), str(dst))
            return {"success": True, "from": str(src), "to": str(dst)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def copy_file(self, source: str, destination: str) -> Dict:
        """Copy a file."""
        try:
            src = _jail(source)
            dst = _jail(destination)
            if not src.exists():
                return {"success": False, "error": f"Source not found: {source}"}
            dst.parent.mkdir(parents=True, exist_ok=True)
            if src.is_dir():
                shutil.copytree(str(src), str(dst))
            else:
                shutil.copy2(str(src), str(dst))
            return {"success": True, "from": str(src), "to": str(dst)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def rename_file(self, old_path: str, new_name: str) -> Dict:
        """Rename a file or folder."""
        try:
            old = _jail(old_path)
            if not old.exists():
                return {"success": False, "error": f"Not found: {old_path}"}
            new = old.parent / new_name
            old.rename(new)
            return {"success": True, "from": str(old), "to": str(new)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def create_folder(self, path: str) -> Dict:
        """Create a directory."""
        try:
            folder_path = _jail(path)
            folder_path.mkdir(parents=True, exist_ok=True)
            return {"success": True, "path": str(folder_path)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def list_folder(self, path: str = "~", show_hidden: bool = False) -> Dict:
        """List folder contents with details."""
        try:
            folder = _jail(path)
            if not folder.exists():
                return {"success": False, "error": f"Not found: {path}"}
            items = []
            for item in sorted(folder.iterdir()):
                if not show_hidden and item.name.startswith("."):
                    continue
                stat = item.stat()
                items.append({
                    "name": item.name,
                    "is_dir": item.is_dir(),
                    "size": stat.st_size,
                    "modified": stat.st_mtime,
                    "extension": item.suffix if item.is_file() else ""
                })
            return {"success": True, "path": str(folder), "items": items, "count": len(items)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def search_files(self, path: str, pattern: str) -> Dict:
        """Search for files matching pattern."""
        try:
            folder = _jail(path)
            if not folder.exists():
                return {"success": False, "error": f"Not found: {path}"}
            matches = list(folder.rglob(pattern))
            results = [{"path": str(m), "is_dir": m.is_dir()} for m in matches[:50]]
            return {"success": True, "matches": results, "count": len(results)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ==========================================
    # BROWSER CONTROL
    # ==========================================

    def open_url(self, url: str) -> Dict:
        """Open URL in default browser."""
        try:
            if not url.startswith(("http://", "https://")):
                url = "https://" + url
            subprocess.Popen(["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"success": True, "url": url, "output": f"Opened {url}"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def open_chrome(self, url: str = "", profile: str = "") -> Dict:
        """Open Chrome browser with optional URL and profile."""
        try:
            cmd = ["google-chrome"]
            if profile:
                cmd.extend([f"--profile-directory={profile}"])
            if url:
                if not url.startswith(("http://", "https://")):
                    url = "https://" + url
                cmd.append(url)
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"success": True, "url": url, "output": "Chrome opened"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def open_firefox(self, url: str = "") -> Dict:
        """Open Firefox browser."""
        try:
            cmd = ["firefox"]
            if url:
                if not url.startswith(("http://", "https://")):
                    url = "https://" + url
                cmd.append(url)
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"success": True, "url": url, "output": "Firefox opened"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def close_browser(self, browser: str = "chrome") -> Dict:
        """Close browser by name."""
        try:
            self.run_command(f"pkill -f {browser}")
            return {"success": True, "output": f"Closed {browser}"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ==========================================
    # APPLICATION CONTROL
    # ==========================================

    def open_app(self, app_name: str, args: List[str] = None) -> Dict:
        """Open any installed application."""
        try:
            cmd = [app_name]
            if args:
                cmd.extend(args)
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"success": True, "app": app_name, "output": f"Opened {app_name}"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def close_app(self, app_name: str) -> Dict:
        """Close an application by name."""
        try:
            self.run_command(f"pkill -f {app_name}")
            return {"success": True, "output": f"Closed {app_name}"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def focus_app(self, app_name: str) -> Dict:
        """Bring application window to focus."""
        try:
            self.run_command(f"wmctrl -a {app_name} 2>/dev/null || xdotool search --name {app_name} windowactivate")
            return {"success": True, "output": f"Focused {app_name}"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def minimize_app(self, app_name: str) -> Dict:
        """Minimize application window."""
        try:
            self.run_command(f"xdotool search --name {app_name} windowminimize")
            return {"success": True, "output": f"Minimized {app_name}"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def maximize_app(self, app_name: str) -> Dict:
        """Maximize application window."""
        try:
            self.run_command(f"xdotool search --name {app_name} windowsize 100% 100%")
            return {"success": True, "output": f"Maximized {app_name}"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def list_windows(self) -> Dict:
        """List all open windows."""
        try:
            result = self.run_command("wmctrl -l 2>/dev/null || xdotool search --name '' getwindowname")
            windows = [line for line in result.get("output", "").split("\n") if line.strip()]
            return {"success": True, "windows": windows}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ==========================================
    # CLIPBOARD OPERATIONS
    # ==========================================

    def get_clipboard(self) -> Dict:
        """Get clipboard content."""
        try:
            result = self.run_command("xclip -selection clipboard -o 2>/dev/null || xsel --clipboard --output 2>/dev/null")
            content = result.get("output", "")
            return {"success": True, "content": content}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def set_clipboard(self, text: str) -> Dict:
        """Set clipboard content."""
        try:
            proc = subprocess.Popen(["xclip", "-selection", "clipboard"], stdin=subprocess.PIPE)
            proc.communicate(text.encode())
            self.clipboard_history.append({"text": text, "time": time.time()})
            return {"success": True, "output": "Clipboard updated"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def copy_text(self, text: str) -> Dict:
        """Copy text to clipboard (alias)."""
        return self.set_clipboard(text)

    def paste_text(self) -> Dict:
        """Paste from clipboard."""
        return self.get_clipboard()

    # ==========================================
    # SCREEN INTERACTION
    # ==========================================

    def take_screenshot(self, output_path: str = None) -> Dict:
        """Take a screenshot of the screen."""
        try:
            if not output_path:
                output_path = f"/tmp/jarvis_screenshot_{int(time.time())}.png"
            else:
                output_path = str(_jail(output_path))  # caller-supplied paths stay in the workspace
            # Try tools in order of reliability
            for cmd in [
                f"scrot '{output_path}'",
                f"maim '{output_path}'",
                f"gnome-screenshot -f '{output_path}'",
                f"import -window root '{output_path}'",
            ]:
                try:
                    subprocess.run(cmd, shell=True, capture_output=True, timeout=5)
                    if os.path.exists(output_path):
                        with open(output_path, "rb") as f:
                            img_bytes = f.read()
                        b64 = base64.b64encode(img_bytes).decode('utf-8')
                        return {"success": True, "path": output_path, "base64": b64, "size": len(img_bytes)}
                except Exception:
                    continue
            return {"success": False, "error": "No screenshot tool available. Install: sudo apt install scrot"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def click_at(self, x: int, y: int, button: str = "left") -> Dict:
        """Click at specific screen coordinates."""
        try:
            btn = 1 if button == "left" else 3 if button == "right" else 2
            self.run_command(f"xdotool mousemove {x} {y} click {btn}")
            return {"success": True, "x": x, "y": y, "button": button}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def double_click(self, x: int, y: int) -> Dict:
        """Double-click at specific screen coordinates."""
        try:
            self.run_command(f"xdotool mousemove {x} {y} click --repeat 2 --delay 100 1")
            return {"success": True, "x": x, "y": y}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def drag(self, from_x: int, from_y: int, to_x: int, to_y: int) -> Dict:
        """Drag the mouse from one point to another (select, move windows, sliders)."""
        try:
            self.run_command(
                f"xdotool mousemove {from_x} {from_y} mousedown 1 "
                f"mousemove {to_x} {to_y} mouseup 1"
            )
            return {"success": True, "from": [from_x, from_y], "to": [to_x, to_y]}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def type_text(self, text: str, delay: float = 0.02) -> Dict:
        """Type text at current cursor position."""
        try:
            # Escape special characters for xdotool
            escaped = text.replace("&", "\\&").replace("'", "\\'")
            self.run_command(f"xdotool type --delay {int(delay*1000)} '{escaped}'")
            return {"success": True, "typed": text}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def press_key(self, key: str) -> Dict:
        """Press a keyboard key."""
        try:
            self.run_command(f"xdotool key {key}")
            return {"success": True, "key": key}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def hotkey(self, keys=None, *args) -> Dict:
        """Press a key combination (e.g., Ctrl+C). Accepts list or varargs."""
        try:
            if keys is None:
                keys = args
            elif isinstance(keys, str):
                keys = [keys] + list(args)
            else:
                keys = list(keys) + list(args)
            combo = "+".join(keys)
            self.run_command(f"xdotool key {combo}")
            return {"success": True, "combo": combo}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def scroll(self, direction: str = "down", amount: int = 5) -> Dict:
        """Scroll mouse wheel."""
        try:
            key = "5" if direction == "down" else "4"
            for _ in range(amount):
                self.run_command(f"xdotool click {key}")
                time.sleep(0.05)
            return {"success": True, "direction": direction, "amount": amount}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def move_mouse(self, x: int, y: int) -> Dict:
        """Move mouse to coordinates."""
        try:
            self.run_command(f"xdotool mousemove {x} {y}")
            return {"success": True, "x": x, "y": y}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ==========================================
    # SYSTEM COMMANDS
    # ==========================================

    def run_command(self, cmd: str, timeout: int = 30) -> Dict:
        """Execute any shell command.

        NOTE (security): shell=True is by design for the agent. Every HTTP path
        reaching this function requires API-key auth (server.py default-deny
        auth_middleware). Do not add unauthenticated routes that call it.
        """
        try:
            self.command_history.append({"cmd": cmd, "time": time.time()})
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
            return {
                "success": result.returncode == 0,
                "output": result.stdout.strip(),
                "error": result.stderr.strip() if result.returncode != 0 else ""
            }
        except subprocess.TimeoutExpired:
            return {"success": False, "error": "Command timed out"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_system_info(self) -> Dict:
        """Get comprehensive system information."""
        try:
            cpu = psutil.cpu_percent(interval=0.1)
            ram = psutil.virtual_memory()
            disk = psutil.disk_usage("/")
            return {
                "success": True,
                "cpu_percent": cpu,
                "ram_total": ram.total,
                "ram_used": ram.used,
                "ram_percent": ram.percent,
                "disk_total": disk.total,
                "disk_used": disk.used,
                "disk_percent": disk.percent,
                "uptime": self.run_command("uptime -p").get("output", "N/A")
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_processes(self, limit: int = 10) -> Dict:
        """Get top processes by CPU/Memory."""
        try:
            procs = []
            for p in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
                try:
                    info = p.info
                    procs.append({
                        "pid": info['pid'],
                        "name": info['name'],
                        "cpu": round(info['cpu_percent'] or 0, 1),
                        "memory": round(info['memory_percent'] or 0, 1)
                    })
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            procs.sort(key=lambda x: x['cpu'] + x['memory'], reverse=True)
            return {"success": True, "processes": procs[:limit]}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def kill_process(self, pid: int = None, name: str = None) -> Dict:
        """Kill a process by PID or name."""
        try:
            if pid:
                p = psutil.Process(pid)
                p.terminate()
                return {"success": True, "killed": f"{p.name()} (PID {pid})"}
            elif name:
                killed = []
                for p in psutil.process_iter(['pid', 'name']):
                    if name.lower() in p.info['name'].lower():
                        p.terminate()
                        killed.append(p.info['name'])
                return {"success": True, "killed": killed}
            return {"success": False, "error": "Provide PID or name"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ==========================================
    # TEXT TO SPEECH (Simple)
    # ==========================================

    def speak(self, text: str, voice: str = "default") -> Dict:
        """Text to speech using espeak or festival."""
        try:
            cmd = f"espeak '{text}' 2>/dev/null || festival --tts 2>/dev/null"
            self.run_command(cmd)
            return {"success": True, "spoken": text}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ==========================================
    # WIFI & NETWORK
    # ==========================================

    def wifi_status(self) -> Dict:
        """Get WiFi status."""
        try:
            result = self.run_command("nmcli -t -f active,ssid dev wifi | grep '^yes'")
            ssid = result.get("output", "Not connected").split(":")[-1]
            signal = self.run_command("nmcli -t -f SIGNAL dev wifi | head -1").get("output", "0")
            return {"success": True, "connected": ssid != "Not connected", "ssid": ssid, "signal": signal}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def list_wifi(self) -> Dict:
        """List available WiFi networks."""
        try:
            result = self.run_command("nmcli device wifi list")
            return {"success": True, "networks": result.get("output", "")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ==========================================
    # VOLUME CONTROL
    # ==========================================

    def set_volume(self, percent: int) -> Dict:
        """Set system volume."""
        try:
            self.run_command(f"amixer set Master {percent}%")
            return {"success": True, "volume": percent}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_volume(self) -> Dict:
        """Get current volume."""
        try:
            result = self.run_command("amixer get Master | grep -oP '\\[\\d+%' | head -1")
            volume = result.get("output", "[0%").replace("[", "").replace("%", "")
            return {"success": True, "volume": int(volume) if volume.isdigit() else 0}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def mute(self) -> Dict:
        """Toggle mute."""
        try:
            self.run_command("amixer set Master toggle")
            return {"success": True, "output": "Volume toggled"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ==========================================
    # POWER MANAGEMENT
    # ==========================================

    def shutdown(self, delay: int = 0) -> Dict:
        """Shutdown the computer."""
        try:
            self.run_command(f"shutdown -h +{delay // 60}" if delay else "shutdown -h now")
            return {"success": True, "output": "Shutting down"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def restart(self) -> Dict:
        """Restart the computer."""
        try:
            self.run_command("reboot")
            return {"success": True, "output": "Restarting"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def suspend(self) -> Dict:
        """Suspend/hibernate the computer."""
        try:
            self.run_command("systemctl suspend")
            return {"success": True, "output": "Suspending"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ==========================================
    # UTILITY
    # ==========================================

    def get_clipboard_history(self) -> List[Dict]:
        """Get clipboard history."""
        return self.clipboard_history[-20:]

    def get_command_history(self) -> List[Dict]:
        """Get command history."""
        return self.command_history[-20:]


# Singleton instance
desktop = DesktopAutomation()
