"""
File Watcher — File monitoring and auto-organize

Watches directories for new/changed files and applies organize rules.
Tracks recent files and manages watched folders.
"""

import os
import json
import shutil
import time
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional
from dataclasses import dataclass, field

from services.config import DATA_DIR


@dataclass
class WatchedFolder:
    path: str = ""
    patterns: list[str] = field(default_factory=lambda: ["*"])
    actions: list[str] = field(default_factory=list)
    enabled: bool = True
    last_scan: str = ""


@dataclass
class OrganizeRule:
    name: str = ""
    pattern: str = ""
    destination: str = ""
    action: str = "move"
    enabled: bool = True


class FileWatcher:
    """File monitoring and auto-organize engine."""

    def __init__(self):
        self._store_path = DATA_DIR / "file_watcher.json"
        self._folders: dict[str, dict] = {}
        self._rules: list[dict] = []
        self._recent_files: list[dict] = []
        self._load_store()

    def _load_store(self):
        try:
            if self._store_path.exists():
                with open(self._store_path) as f:
                    data = json.load(f)
                    self._folders = data.get("folders", {})
                    self._rules = data.get("rules", [])
                    self._recent_files = data.get("recent_files", [])
        except Exception:
            pass

    def _save_store(self):
        try:
            DATA_DIR.mkdir(exist_ok=True)
            with open(self._store_path, "w") as f:
                json.dump(
                    {
                        "folders": self._folders,
                        "rules": self._rules,
                        "recent_files": self._recent_files[-500:],
                    },
                    f,
                    indent=2,
                )
        except Exception:
            pass

    def add_folder(
        self,
        path: str,
        patterns: Optional[list[str]] = None,
        actions: Optional[list[str]] = None,
    ) -> dict:
        """Start watching a folder."""
        path = os.path.abspath(path)
        self._folders[path] = {
            "path": path,
            "patterns": patterns or ["*"],
            "actions": actions or ["track"],
            "enabled": True,
            "last_scan": datetime.now().isoformat(),
        }
        self._save_store()
        return self._folders[path]

    def remove_folder(self, path: str) -> bool:
        """Stop watching a folder."""
        path = os.path.abspath(path)
        if path in self._folders:
            del self._folders[path]
            self._save_store()
            return True
        return False

    def scan_folder(self, path: Optional[str] = None) -> list[dict]:
        """Scan for new/changed files."""
        folders_to_scan = []
        if path:
            path = os.path.abspath(path)
            if path in self._folders:
                folders_to_scan.append(self._folders[path])
        else:
            folders_to_scan = [f for f in self._folders.values() if f.get("enabled")]

        found = []
        for folder in folders_to_scan:
            folder_path = folder.get("path", "")
            patterns = folder.get("patterns", ["*"])
            if not os.path.isdir(folder_path):
                continue

            try:
                p = Path(folder_path)
                for pattern in patterns:
                    for file_path in p.glob(pattern):
                        if file_path.is_file():
                            stat = file_path.stat()
                            file_info = {
                                "path": str(file_path),
                                "name": file_path.name,
                                "size": stat.st_size,
                                "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                                "extension": file_path.suffix.lower(),
                                "folder": folder_path,
                            }
                            found.append(file_info)
                            if file_info not in self._recent_files:
                                self._recent_files.append(file_info)

                folder["last_scan"] = datetime.now().isoformat()
            except Exception:
                continue

        self._recent_files = self._recent_files[-500:]
        self._save_store()
        return found

    def auto_organize(self, file_path: str, rules: Optional[list[dict]] = None) -> dict:
        """Move/rename a file based on rules."""
        file_path = os.path.abspath(file_path)
        if not os.path.exists(file_path):
            return {"success": False, "error": "File not found"}

        rules = rules or self._rules
        file_name = os.path.basename(file_path)
        ext = Path(file_path).suffix.lower()

        for rule in rules:
            if not rule.get("enabled", True):
                continue
            pattern = rule.get("pattern", "").lower()
            if pattern and (pattern in file_name.lower() or pattern == ext):
                dest_dir = rule.get("destination", "")
                action = rule.get("action", "move")
                if not dest_dir:
                    continue

                dest_dir = os.path.expanduser(dest_dir)
                os.makedirs(dest_dir, exist_ok=True)
                dest_path = os.path.join(dest_dir, file_name)

                try:
                    if action == "move":
                        shutil.move(file_path, dest_path)
                    elif action == "copy":
                        shutil.copy2(file_path, dest_path)
                    elif action == "rename":
                        new_name = rule.get("new_name", file_name)
                        dest_path = os.path.join(dest_dir, new_name)
                        shutil.move(file_path, dest_path)

                    return {
                        "success": True,
                        "action": action,
                        "source": file_path,
                        "destination": dest_path,
                        "rule": rule.get("name", ""),
                    }
                except Exception as e:
                    return {"success": False, "error": str(e)}

        return {"success": False, "error": "No matching rule"}

    def get_watched_folders(self) -> list[dict]:
        """List monitored directories."""
        return list(self._folders.values())

    def get_recent_files(self, hours: int = 24) -> list[dict]:
        """Get recently modified files."""
        cutoff = datetime.now() - timedelta(hours=hours)
        recent = []
        for f in self._recent_files:
            try:
                mod_time = datetime.fromisoformat(f.get("modified", ""))
                if mod_time >= cutoff:
                    recent.append(f)
            except Exception:
                continue
        return recent

    def create_rule(
        self,
        name: str,
        pattern: str,
        destination: str,
        action: str = "move",
    ) -> dict:
        """Create an auto-organize rule."""
        rule = {
            "name": name,
            "pattern": pattern,
            "destination": destination,
            "action": action,
            "enabled": True,
        }
        self._rules.append(rule)
        self._save_store()
        return rule

    def get_rules(self) -> list[dict]:
        """List all organize rules."""
        return list(self._rules)

    def apply_rules(self, folder_path: Optional[str] = None) -> list[dict]:
        """Apply all rules to a folder."""
        results = []
        if folder_path:
            folder_path = os.path.abspath(folder_path)
            if not os.path.isdir(folder_path):
                return results
            files = list(Path(folder_path).rglob("*"))
        else:
            files = []
            for folder in self._folders.values():
                if folder.get("enabled"):
                    p = Path(folder.get("path", ""))
                    if p.is_dir():
                        files.extend(p.rglob("*"))

        for f in files:
            if f.is_file():
                result = self.auto_organize(str(f))
                if result.get("success"):
                    results.append(result)

        return results


# Singleton instance
file_watcher = FileWatcher()
