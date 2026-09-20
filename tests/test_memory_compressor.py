"""Tests for MemoryCompressor using in-memory SQLite (no real DB)."""
import sys
import os
import json
import time
import tempfile
import sqlite3

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.memory_compressor import MemoryCompressor


class FakeMemoryDB:
    """In-memory SQLite stand-in for MemoryDB."""

    def __init__(self):
        self._conn = sqlite3.connect(":memory:", check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("""
            CREATE TABLE conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT DEFAULT 'default',
                role TEXT NOT NULL,
                message TEXT NOT NULL,
                agent TEXT DEFAULT 'JARVIS',
                timestamp REAL NOT NULL
            )
        """)
        self._conn.commit()

    def _get_conn(self):
        return self._conn

    def save_message(self, role, message, agent="JARVIS", session_id="default"):
        self._conn.execute(
            "INSERT INTO conversations (session_id, role, message, agent, timestamp) VALUES (?, ?, ?, ?, ?)",
            (session_id, role, message, agent, time.time())
        )
        self._conn.commit()


def _seed_conversations(db: FakeMemoryDB, session_id: str, count: int, base_ts: float):
    msgs = [
        "My email is test@example.com",
        "I need to schedule a meeting for tomorrow at 3pm",
        "Check this link: https://example.com/docs",
        "Call me at +1-555-123-4567",
        "Just a regular message about work",
        "The deadline is next Friday",
    ]
    for i in range(count):
        role = "user" if i % 2 == 0 else "assistant"
        text = msgs[i % len(msgs)]
        db._conn.execute(
            "INSERT INTO conversations (session_id, role, message, agent, timestamp) VALUES (?, ?, ?, ?, ?)",
            (session_id, role, text, "JARVIS", base_ts + i * 60)
        )
    db._conn.commit()


@pytest.fixture
def fake_db():
    return FakeMemoryDB()


@pytest.fixture
def compressor(fake_db):
    return MemoryCompressor(fake_db)


def test_compress_old_conversations(compressor, fake_db):
    old_ts = time.time() - (60 * 86400)
    _seed_conversations(fake_db, "sess_old_1", 6, old_ts)
    _seed_conversations(fake_db, "sess_old_2", 4, old_ts + 3600)

    result = compressor.compress_old_conversations(older_than_days=30)
    assert result["compressed_sessions"] == 2

    stats = compressor.get_compression_stats()
    assert stats["original_conversations"] == 0
    assert stats["compressed_memories"] == 2

    memories = compressor.get_compressed_memories()
    assert len(memories) == 2
    facts = memories[0]["key_facts"]
    assert any("email" in f for f in facts)


def test_archive_to_json(compressor, fake_db):
    old_ts = time.time() - (100 * 86400)
    _seed_conversations(fake_db, "sess_archive", 4, old_ts)
    compressor.compress_old_conversations(older_than_days=30)

    result = compressor.archive_to_json(older_than_days=90)
    assert result["archived_count"] == 1
    assert result["files_written"] == 1

    stats = compressor.get_compression_stats()
    assert stats["archived_memories"] == 1
    assert stats["compressed_memories"] == 0

    archive_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "archive")
    json_files = [f for f in os.listdir(archive_dir) if f.startswith("conversations_") and f.endswith(".json")]
    assert len(json_files) >= 1
    with open(os.path.join(archive_dir, json_files[0])) as f:
        data = json.load(f)
    assert any(item["session_id"] == "sess_archive" for item in data)

    for f in json_files:
        os.remove(os.path.join(archive_dir, f))


def test_get_compressed_memories(compressor, fake_db):
    old_ts = time.time() - (40 * 86400)
    _seed_conversations(fake_db, "sess_list", 5, old_ts)
    compressor.compress_old_conversations(older_than_days=30)

    memories = compressor.get_compressed_memories(limit=10)
    assert len(memories) == 1
    assert memories[0]["session_id"] == "sess_list"
    assert memories[0]["message_count"] == 5
    assert isinstance(memories[0]["key_facts"], list)
    assert "date_range" in memories[0]


def test_get_compression_stats(compressor, fake_db):
    old_ts = time.time() - (50 * 86400)
    _seed_conversations(fake_db, "s1", 3, old_ts)
    _seed_conversations(fake_db, "s2", 4, old_ts)
    compressor.compress_old_conversations(older_than_days=30)

    stats = compressor.get_compression_stats()
    assert stats["original_conversations"] == 0
    assert stats["compressed_memories"] == 2
    assert stats["archived_memories"] == 0


def test_auto_compress(compressor, fake_db):
    very_old = time.time() - (100 * 86400)
    recent_old = time.time() - (40 * 86400)
    _seed_conversations(fake_db, "sess_very_old", 4, very_old)
    _seed_conversations(fake_db, "sess_recent_old", 3, recent_old)

    result = compressor.auto_compress()
    assert "compression" in result
    assert "archival" in result
    assert "stats" in result
    assert result["compression"]["compressed_sessions"] == 2
    assert result["archival"]["archived_count"] == 1

    stats = result["stats"]
    assert stats["archived_memories"] == 1
    assert stats["compressed_memories"] == 1
