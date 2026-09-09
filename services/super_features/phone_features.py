# Phone Features - App Usage, Call Log, SMS, Battery, Photo Sync, Location

import subprocess
from typing import Dict

class AppUsageTracker:
    def get_usage(self, package: str = "") -> Dict:
        try:
            if package:
                result = subprocess.run(["adb", "shell", "dumpsys", "usagestats"], capture_output=True, text=True, timeout=5)
                return {"success": True, "output": result.stdout[:500]}
            return {"success": True, "message": "Specify package name"}
        except Exception as e:
            return {"success": False, "error": str(e)}

class CallLog:
    def get_recent(self, limit: int = 10) -> list:
        try:
            result = subprocess.run(["adb", "shell", "content", "query", "--uri", "content://call_log/calls",
                                     "--projection", "number:type:date:duration"], capture_output=True, text=True, timeout=5)
            calls = []
            for line in result.stdout.strip().split('\n')[:limit]:
                if 'Row:' in line:
                    calls.append({"raw": line})
            return calls
        except Exception:
            return []

class SMSAutomation:
    def get_recent(self, limit: int = 10) -> list:
        try:
            result = subprocess.run(["adb", "shell", "content", "query", "--uri", "content://sms/inbox",
                                     "--projection", "address:body:date"], capture_output=True, text=True, timeout=5)
            messages = []
            for line in result.stdout.strip().split('\n')[:limit]:
                if 'Row:' in line:
                    messages.append({"raw": line})
            return messages
        except Exception:
            return []

class BatteryOptimizer:
    def get_status(self) -> Dict:
        try:
            result = subprocess.run(["adb", "shell", "dumpsys", "battery"], capture_output=True, text=True, timeout=5)
            return {"success": True, "output": result.stdout[:500]}
        except Exception:
            return {"success": False, "error": "Phone not connected"}

class PhotoSync:
    def pull_photos(self, destination: str = "/tmp/photos") -> Dict:
        try:
            import os
            os.makedirs(destination, exist_ok=True)
            result = subprocess.run(["adb", "pull", "/sdcard/DCIM/Camera/", destination],
                                    capture_output=True, text=True, timeout=30)
            return {"success": True, "destination": destination, "output": result.stdout}
        except Exception as e:
            return {"success": False, "error": str(e)}

class LocationTracker:
    def get_location(self) -> Dict:
        try:
            result = subprocess.run(["adb", "shell", "dumpsys", "location"], capture_output=True, text=True, timeout=5)
            return {"success": True, "output": result.stdout[:500]}
        except Exception:
            return {"success": False, "error": "Phone not connected"}
