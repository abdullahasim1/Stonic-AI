"""
services/passive_ingestor.py
===========================
Passive Background Ingestion Engine for Stonic AI (Memory Brain 3.0).
Silently observes local Git commits, workspace modifications, and code milestones,
logging them into episodic memory without interrupting the user.
"""

import asyncio
import os
import subprocess
import json
from pathlib import Path
from typing import Optional, Dict
from datetime import datetime

from agents.memory_db import memory_db

PROJECT_ROOT = Path(__file__).parent.parent
STATE_FILE = PROJECT_ROOT / "data" / "ingestor_state.json"

class PassiveWorkspaceIngestor:
    def __init__(self, workspace_path: str = str(PROJECT_ROOT), check_interval: int = 1800):
        self.workspace_path = workspace_path
        self.check_interval = check_interval
        self._running = False
        self._task: Optional[asyncio.Task] = None
        self._state: Dict = self._load_state()

    def _load_state(self) -> Dict:
        if STATE_FILE.exists():
            try:
                with open(STATE_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {"last_commit": "", "last_scan": 0}

    def _save_state(self):
        STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        try:
            with open(STATE_FILE, "w", encoding="utf-8") as f:
                json.dump(self._state, f, indent=2)
        except Exception as e:
            print(f"[PassiveIngestor] Warning: Failed to save state: {e}")

    async def scan_now(self) -> Optional[Dict]:
        """Perform a single passive inspection of the git repository and workspace."""
        try:
            # 1. Get latest commit
            proc = await asyncio.create_subprocess_exec(
                "git", "log", "-n", "1", "--format=%H|%s|%an|%ar",
                cwd=self.workspace_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, _ = await proc.communicate()
            if proc.returncode != 0 or not stdout:
                return None

            line = stdout.decode().strip()
            if not line:
                return None

            parts = line.split("|")
            if len(parts) < 4:
                return None

            commit_hash, subject, author, rel_time = parts[0], parts[1], parts[2], parts[3]

            # Check if already processed
            last_commit = self._state.get("last_commit", "")
            if commit_hash == last_commit:
                return None # Already up to date

            # 2. Get active branch
            proc_branch = await asyncio.create_subprocess_exec(
                "git", "branch", "--show-current",
                cwd=self.workspace_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            out_branch, _ = await proc_branch.communicate()
            branch = out_branch.decode().strip() if out_branch else "main"

            # 3. Formulate episodic memory record
            summary = f"Code Progress: Committed '{subject}' on branch '{branch}' ({rel_time})."
            key_events = ["git_commit", branch, commit_hash[:7]]

            memory_db.save_episodic_journal(
                summary=summary,
                key_events=key_events,
                sentiment="positive"
            )

            # Update state
            self._state["last_commit"] = commit_hash
            self._state["last_scan"] = datetime.now().timestamp()
            self._state["last_subject"] = subject
            self._save_state()

            print(f"[PassiveIngestor] 📥 Ingested new code milestone into Stonic memory: '{subject}'")
            return {
                "commit": commit_hash[:7],
                "subject": subject,
                "branch": branch,
                "author": author,
                "ingested": True
            }

        except Exception as e:
            print(f"[PassiveIngestor] Error scanning workspace: {e}")
            return None

    def check_workspace_sync(self) -> Optional[Dict]:
        """Synchronous check of git log and workspace state."""
        try:
            res = subprocess.run(
                ["git", "log", "-n", "1", "--format=%H|%s|%an|%ar"],
                cwd=self.workspace_path,
                capture_output=True,
                text=True
            )
            if res.returncode != 0 or not res.stdout.strip():
                return None
            parts = res.stdout.strip().split("|")
            if len(parts) < 4:
                return None
            commit_hash, subject, author, rel_time = parts[0], parts[1], parts[2], parts[3]
            return {
                "commit": commit_hash[:7],
                "subject": subject,
                "author": author,
                "rel_time": rel_time
            }
        except Exception as e:
            return None

    async def start(self):
        """Start background polling worker."""
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._poll_loop())
        print(f"[PassiveIngestor] 🚀 Passive Workspace Ingestion running (interval: {self.check_interval}s)")

    async def _poll_loop(self):
        # Initial scan on startup after 10 seconds delay
        await asyncio.sleep(10)
        while self._running:
            try:
                await self.scan_now()
            except Exception as e:
                print(f"[PassiveIngestor] Poll loop error: {e}")
            await asyncio.sleep(self.check_interval)

    def stop(self):
        self._running = False
        if self._task:
            self._task.cancel()

passive_ingestor = PassiveWorkspaceIngestor()
