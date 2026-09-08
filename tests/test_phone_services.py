"""Tests for NetworkBridge, ScreenMirror, and NotificationRelay services."""

import sys
import os
import time
import tempfile
import json
import pytest
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.network_bridge import NetworkBridge
from services.screen_mirror import ScreenMirror
from services.notification_relay import NotificationRelay


class TestNetworkBridge:
    """Tests for NetworkBridge service."""

    def setup_method(self):
        self.bridge = NetworkBridge()

    def test_initial_state(self):
        """Bridge starts disconnected."""
        assert not self.bridge._connected
        assert self.bridge._connection_mode is None
        assert self.bridge._phone_ip is None

    def test_get_connection_methods(self):
        """Can list available connection methods."""
        methods = self.bridge.get_connection_methods()
        assert isinstance(methods, list)
        assert len(methods) == 4
        method_names = [m["name"] for m in methods]
        assert "USB" in method_names
        assert "WiFi (Same Network)" in method_names
        assert "Tailscale VPN" in method_names
        assert "Telegram Bridge" in method_names

    def test_get_bridge_status(self):
        """Bridge status returns correct structure."""
        status = self.bridge.get_status()
        assert "connected" in status
        assert "mode" in status
        assert "phone_ip" in status
        assert "auto_reconnect" in status
        assert "connection_history" in status

    def test_disconnect_when_not_connected(self):
        """Disconnect returns success even when not connected."""
        result = self.bridge.disconnect()
        assert result["success"] is True

    def test_dbm_to_percent(self):
        """Signal strength conversion works."""
        assert NetworkBridge._dbm_to_percent(-50) == 100
        assert NetworkBridge._dbm_to_percent(-70) == 70
        assert NetworkBridge._dbm_to_percent(-90) == 40
        assert NetworkBridge._dbm_to_percent(-110) == 10

    def test_phone_status_when_disconnected(self):
        """Phone status returns disconnected when no connection."""
        status = self.bridge.get_phone_status()
        assert status["connected"] is False

    def test_remote_command_when_disconnected(self):
        """Remote commands fail gracefully when disconnected."""
        result = self.bridge.remote_shell("ls")
        assert result["success"] is False

    def test_remote_tap_when_disconnected(self):
        """Remote tap fails gracefully when disconnected."""
        result = self.bridge.remote_tap(0.5, 0.5)
        assert result["success"] is False

    def test_connection_history_logging(self):
        """Connection events are logged to history."""
        self.bridge._log_connection("wifi", "test connected")
        self.bridge._log_connection("wifi", "test disconnected")
        assert len(self.bridge._connection_history) == 2
        assert self.bridge._connection_history[0]["event"] == "test connected"


class TestScreenMirror:
    """Tests for ScreenMirror service."""

    def setup_method(self):
        self.mirror = ScreenMirror()

    def test_initial_state(self):
        """Mirror starts with no active stream."""
        assert not self.mirror._streaming
        assert self.mirror._scrcpy_process is None

    def test_status_when_no_stream(self):
        """Status reports correctly when not streaming."""
        status = self.mirror.get_status()
        assert status["streaming"] is False
        assert "scrcpy_available" in status

    def test_stop_stream_when_not_running(self):
        """Stop stream returns success when nothing is running."""
        result = self.mirror.stop_stream()
        assert result["success"] is True

    def test_get_snapshot_no_device(self):
        """Snapshot fails gracefully when no device connected."""
        result = self.mirror.get_snapshot()
        assert result["success"] is False


class TestNotificationRelay:
    """Tests for NotificationRelay service."""

    def setup_method(self):
        self.relay = NotificationRelay()

    def test_initial_state(self):
        """Relay starts with empty history."""
        assert len(self.relay._history) == 0
        assert len(self.relay._seen_hashes) == 0

    def test_add_filter(self):
        """Can add app to filter list."""
        result = self.relay.add_filter("com.spam.app")
        assert result["success"] is True
        assert "com.spam.app" in self.relay._filters

    def test_add_filter_dedup(self):
        """Adding same filter twice doesn't duplicate."""
        self.relay.add_filter("com.test")
        self.relay.add_filter("com.test")
        assert self.relay._filters.count("com.test") == 1

    def test_remove_filter(self):
        """Can remove app from filter list."""
        self.relay.add_filter("com.test")
        result = self.relay.remove_filter("com.test")
        assert result["success"] is True
        assert "com.test" not in self.relay._filters

    def test_is_filtered(self):
        """Filtered apps are correctly identified."""
        self.relay.add_filter("spam")
        assert self.relay._is_filtered("com.spam.app") is True
        assert self.relay._is_filtered("com.good.app") is False

    def test_get_history(self):
        """Can retrieve notification history."""
        self.relay._history.append({"app": "test", "title": "hi"})
        history = self.relay.get_history(limit=5)
        assert len(history) == 1
        assert history[0]["app"] == "test"

    def test_clear_history(self):
        """Clear history empties everything."""
        self.relay._history.append({"app": "test"})
        self.relay._seen_hashes.add("abc123")
        self.relay.clear_history()
        assert len(self.relay._history) == 0
        assert len(self.relay._seen_hashes) == 0

    def test_get_status(self):
        """Status returns correct structure."""
        status = self.relay.get_status()
        assert "active" in status
        assert "filters" in status
        assert "history_count" in status

    def test_parse_notif_block(self):
        """Can parse a notification block."""
        lines = [
            "  pkg=com.whatsapp",
            "  android.title=Alice",
            "  android.text=Hey!",
        ]
        notif = self.relay._parse_notif_block(lines, "2026-01-01T12:00:00")
        assert notif is not None
        assert notif["app"] == "com.whatsapp"
        assert notif["title"] == "Alice"
        assert notif["text"] == "Hey!"

    def test_parse_empty_block(self):
        """Empty notification block returns None."""
        notif = self.relay._parse_notif_block([], "2026-01-01T12:00:00")
        assert notif is None
