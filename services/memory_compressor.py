"""Memory compression and archival for old conversations."""
import sqlite3
import os
import re
import json
import time
from typing import List, Dict, Optional
from datetime import datetime, timedelta


class MemoryCompressor:
    """Compresses old conversations into summaries and archives them."""

    def __init__(self, memory_db):
        self.memory_db = memory_db
        self._ensure_tables()

    def _ensure_tables(self):
        with self.memory_db._get_conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS compressed_memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    date_range TEXT NOT NULL,
                    message_count INTEGER DEFAULT 0,
                    summary_text TEXT NOT NULL,
                    key_facts TEXT DEFAULT '[]',
                    compressed_at REAL NOT NULL,
                    archived INTEGER DEFAULT 0
                )
            """)
            conn.commit()

    def _extract_key_facts(self, messages: List[Dict]) -> List[str]:
        facts = []
        for msg in messages:
            text = msg.get("message", "") or msg.get("text", "")
            if not text:
                continue

            for match in re.finditer(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', text):
                facts.append(f"email: {match.group()}")

            for match in re.finditer(r'[\+]?[\d]{1,3}[-.\s]?\(?\d{1,4}\)?[-.\s]?\d{1,4}[-.\s]?\d{1,9}', text):
                val = match.group().strip()
                if len(val) >= 8:
                    facts.append(f"phone: {val}")

            for match in re.finditer(r'https?://[^\s<>"]+', text):
                facts.append(f"url: {match.group()}")

            if re.search(r'\b\d{1,2}[:/]\d{2}\b', text):
                for match in re.finditer(r'\b\d{1,2}[:/]\d{2}(?:\s*(?:am|pm|AM|PM))?\b', text):
                    facts.append(f"time_ref: {match.group()}")

            if re.search(r'\b(?:meeting|call|deadline|due|schedule)\b', text, re.I):
                for match in re.finditer(r'(?:meeting|call|deadline|due|schedule)[^.!?\n]{0,80}', text, re.I):
                    facts.append(f"event: {match.group().strip()}")

        seen = set()
        unique = []
        for f in facts:
            if f not in seen:
                seen.add(f)
                unique.append(f)
        return unique[:20]

    def _build_summary(self, messages: List[Dict], session_id: str) -> str:
        user_msgs = [m.get("message", "") or m.get("text", "") for m in messages if m.get("role") == "user"]
        agent_msgs = [m.get("message", "") or m.get("text", "") for m in messages if m.get("role") != "user"]

        parts = [f"Session {session_id}: {len(messages)} messages"]
        if user_msgs:
            topics = [m[:80] for m in user_msgs[:5]]
            parts.append("User discussed: " + "; ".join(topics))
        if agent_msgs:
            last_reply = agent_msgs[-1][:120]
            parts.append(f"Last agent reply: {last_reply}")
        return " | ".join(parts)

    def compress_old_conversations(self, older_than_days: int = 30) -> Dict:
        cutoff = time.time() - (older_than_days * 86400)
        conn = self.memory_db._get_conn()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT DISTINCT session_id FROM conversations WHERE timestamp < ?",
            (cutoff,)
        )
        session_ids = [r[0] for r in cursor.fetchall()]

        compressed = 0
        for sid in session_ids:
            cursor.execute(
                "SELECT id, session_id, role, message, agent, timestamp FROM conversations WHERE session_id = ? AND timestamp < ? ORDER BY id ASC",
                (sid, cutoff)
            )
            rows = cursor.fetchall()
            if not rows:
                continue

            messages = [dict(r) for r in rows]
            timestamps = [r["timestamp"] for r in messages]
            date_start = datetime.fromtimestamp(min(timestamps)).strftime("%Y-%m-%d")
            date_end = datetime.fromtimestamp(max(timestamps)).strftime("%Y-%m-%d")

            key_facts = self._extract_key_facts(messages)
            summary = self._build_summary(messages, sid)

            cursor.execute(
                """INSERT INTO compressed_memories (session_id, date_range, message_count, summary_text, key_facts, compressed_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (sid, f"{date_start} to {date_end}", len(messages), summary, json.dumps(key_facts), max(timestamps))
            )

            ids = [r["id"] for r in messages]
            if ids:
                placeholders = ",".join("?" * len(ids))
                cursor.execute(f"DELETE FROM conversations WHERE id IN ({placeholders})", ids)

            compressed += 1

        conn.commit()
        return {"compressed_sessions": compressed, "older_than_days": older_than_days}

    def archive_to_json(self, older_than_days: int = 90) -> Dict:
        cutoff = time.time() - (older_than_days * 86400)
        conn = self.memory_db._get_conn()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT id, session_id, date_range, message_count, summary_text, key_facts, compressed_at FROM compressed_memories WHERE compressed_at < ? AND archived = 0",
            (cutoff,)
        )
        rows = cursor.fetchall()
        if not rows:
            return {"archived_count": 0, "files_written": 0}

        by_month = {}
        for r in rows:
            dt = datetime.fromtimestamp(r["compressed_at"])
            month_key = dt.strftime("%Y_%m")
            by_month.setdefault(month_key, []).append({
                "session_id": r["session_id"],
                "date_range": r["date_range"],
                "message_count": r["message_count"],
                "summary_text": r["summary_text"],
                "key_facts": json.loads(r["key_facts"]),
                "compressed_at": datetime.fromtimestamp(r["compressed_at"]).isoformat()
            })

        archive_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "archive")
        os.makedirs(archive_dir, exist_ok=True)

        ids_to_archive = [r["id"] for r in rows]
        files_written = 0
        for month_key, items in by_month.items():
            filepath = os.path.join(archive_dir, f"conversations_{month_key}.json")
            existing = []
            if os.path.exists(filepath):
                with open(filepath, "r") as f:
                    existing = json.load(f)
            existing.extend(items)
            with open(filepath, "w") as f:
                json.dump(existing, f, indent=2)
            files_written += 1

        if ids_to_archive:
            placeholders = ",".join("?" * len(ids_to_archive))
            cursor.execute(f"UPDATE compressed_memories SET archived = 1 WHERE id IN ({placeholders})", ids_to_archive)
            conn.commit()

        return {"archived_count": len(ids_to_archive), "files_written": files_written}

    def get_compressed_memories(self, limit: int = 50) -> List[Dict]:
        conn = self.memory_db._get_conn()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, session_id, date_range, message_count, summary_text, key_facts, compressed_at, archived FROM compressed_memories ORDER BY compressed_at DESC LIMIT ?",
            (limit,)
        )
        results = []
        for r in cursor.fetchall():
            row = dict(r)
            row["key_facts"] = json.loads(row["key_facts"])
            results.append(row)
        return results

    def get_compression_stats(self) -> Dict:
        conn = self.memory_db._get_conn()
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM conversations")
        original = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM compressed_memories WHERE archived = 0")
        compressed = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM compressed_memories WHERE archived = 1")
        archived = cursor.fetchone()[0]

        return {
            "original_conversations": original,
            "compressed_memories": compressed,
            "archived_memories": archived
        }

    def auto_compress(self) -> Dict:
        compress_result = self.compress_old_conversations(older_than_days=30)
        archive_result = self.archive_to_json(older_than_days=90)
        stats = self.get_compression_stats()
        return {
            "compression": compress_result,
            "archival": archive_result,
            "stats": stats
        }
