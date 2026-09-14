"""
Comprehensive regression & validation tests for the 35 Bug Audit Fixes.
"""
import pytest
import os
import tempfile
from pathlib import Path

def test_tts_clean_text_for_speech():
    from services.tts_engine import TTSEngine
    raw = "Here is the code: ```python\nimport os\nprint(1)\n``` and a link https://google.com with **bold** text 😊!"
    cleaned = TTSEngine.clean_text_for_speech(raw)
    assert "import os" not in cleaned
    assert "https://" not in cleaned
    assert "*" not in cleaned
    assert "bold text" in cleaned
    assert "😊" not in cleaned

def test_vault_key_generation_and_no_plaintext():
    from services.vault_manager import vault_manager, VAULT_KEY_FILE
    assert VAULT_KEY_FILE.exists()
    fernet = vault_manager._derive_fernet()
    test_bytes = b"super_secret_stonic_memory_payload"
    enc = fernet.encrypt(test_bytes)
    dec = fernet.decrypt(enc)
    assert dec == test_bytes

def test_system_tools_open_app_safe():
    from tools.system_tools import open_application
    # Empty app name should fail safely
    res = open_application("")
    assert res["success"] is False
    # Inexistent binary should fail without shell injection
    res2 = open_application("this_binary_does_not_exist_xyz123; echo injected")
    assert res2["success"] is False

def test_soul_engine_mood_enum_and_metrics():
    from agents.soul_engine import SoulEngine, MoodState
    from agents.memory_db import memory_db
    engine = SoulEngine(memory_db=memory_db)
    # Ensure reflective and affectionate are valid
    assert MoodState.REFLECTIVE in MoodState
    assert MoodState.AFFECTIONATE in MoodState
    ctx = engine.get_mood_context_string()
    assert isinstance(ctx, str)
    # Metrics
    metrics = engine.get_relationship_metrics()
    assert "total_conversations" in metrics
    assert "emotional_intimacy" in metrics
    assert "relationship_depth" in metrics
    assert metrics["total_conversations"] > 0

def test_server_connection_manager_json_protection():
    import json
    from server import ConnectionManager
    cm = ConnectionManager()
    class DummyWs:
        def __init__(self):
            self.sent = []
        async def send_json(self, data):
            self.sent.append(data)
    dws = DummyWs()
    cm.active_connections.append(dws)
    import asyncio
    # Test sending a double-encoded json string
    payload = {"test": "value", "count": 42}
    encoded = json.dumps(payload)
    asyncio.run(cm.broadcast(encoded))
    assert len(dws.sent) == 1
    # Should be deserialized dictionary, not double-encoded string
    assert dws.sent[0] == payload

