# Browser Features - Tab Manager, YouTube Control

import subprocess
from typing import Dict

class TabManager:
    def get_tabs(self) -> list:
        try:
            result = subprocess.run(["xdotool", "search", "--name", "Mozilla Firefox"], capture_output=True, text=True, timeout=5)
            tabs = []
            for line in result.stdout.strip().split('\n'):
                if line.strip():
                    tabs.append({"window_id": line.strip()})
            return tabs
        except Exception:
            return []

class YouTubeControl:
    def search(self, query: str) -> list:
        try:
            url = f"https://www.youtube.com/results?search_query={query.replace(' ', '+')}"
            subprocess.Popen(["xdg-open", url])
            return [{"title": query, "url": url, "status": "opened"}]
        except Exception:
            return []

    def open(self, url: str) -> Dict:
        try:
            subprocess.Popen(["xdg-open", url])
            return {"success": True, "url": url}
        except Exception as e:
            return {"success": False, "error": str(e)}
