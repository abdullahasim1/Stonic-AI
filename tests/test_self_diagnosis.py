"""Tests for Self-Diagnosis — System Health Monitoring + Alerts."""
import sys
import os
import json
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock, AsyncMock, mock_open

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.self_diagnosis import SelfDiagnosis


class TestSelfDiagnosis:
    def test_init_creates_store(self, tmp_path):
        store = tmp_path / "health.json"
        sd = SelfDiagnosis(store_path=store)
        assert sd._store_path == store
        assert sd._checks == {}
        assert sd._alerts == []

    def test_init_loads_existing(self, tmp_path):
        store = tmp_path / "health.json"
        store.write_text(json.dumps({"checks": {"mem": {"status": "ok"}}, "alerts": []}))
        sd = SelfDiagnosis(store_path=store)
        assert "mem" in sd._checks

    @pytest.mark.asyncio
    async def test_check_memory_returns_ok(self, tmp_path):
        sd = SelfDiagnosis(store_path=tmp_path / "h.json")
        meminfo = "MemTotal: 16000000 kB\nMemAvailable: 12000000 kB\n"
        with patch("builtins.open", mock_open(read_data=meminfo)):
            result = await sd.check_memory()
        assert result["status"] == "ok"
        assert result["component"] == "memory"

    @pytest.mark.asyncio
    async def test_check_disk_returns_ok(self, tmp_path):
        sd = SelfDiagnosis(store_path=tmp_path / "h.json")
        mock_stat = MagicMock()
        mock_stat.f_blocks = 1000
        mock_stat.f_bavail = 500
        mock_stat.f_frsize = 4096
        with patch("services.self_diagnosis.os.statvfs", return_value=mock_stat):
            result = await sd.check_disk()
        assert result["status"] == "ok"
        assert result["component"] == "disk"

    @pytest.mark.asyncio
    async def test_check_cpu_returns_ok(self, tmp_path):
        sd = SelfDiagnosis(store_path=tmp_path / "h.json")
        loadavg = "0.50 0.60 0.70 1/400 100\n"
        with patch("builtins.open", mock_open(read_data=loadavg)):
            with patch("services.self_diagnosis.os.cpu_count", return_value=8):
                result = await sd.check_cpu()
        assert result["status"] == "ok"
        assert result["component"] == "cpu"

    @pytest.mark.asyncio
    async def test_check_code_health_no_errors(self, tmp_path):
        sd = SelfDiagnosis(store_path=tmp_path / "h.json")
        with patch("py_compile.compile"), \
             patch("importlib.import_module"), \
             patch("pathlib.Path.exists", return_value=True):
            result = await sd.check_code_health()
        assert result["component"] == "code"

    @pytest.mark.asyncio
    async def test_run_full_check_returns_all_components(self, tmp_path):
        sd = SelfDiagnosis(store_path=tmp_path / "h.json")
        meminfo = "MemTotal: 16000000 kB\nMemAvailable: 12000000 kB\n"
        mock_stat = MagicMock(f_blocks=1000, f_bavail=500, f_frsize=4096)
        loadavg = "0.50 0.60 0.70 1/400 100\n"

        with patch("builtins.open", mock_open(read_data=meminfo)), \
             patch("services.self_diagnosis.os.statvfs", return_value=mock_stat), \
             patch("services.self_diagnosis.os.cpu_count", return_value=8), \
             patch("pathlib.Path.exists", return_value=True), \
             patch("importlib.import_module"):
            # Mock the network and services checks to avoid real calls
            sd.check_network = AsyncMock(return_value={"component": "network", "status": "ok", "message": "ok"})
            sd.check_services = AsyncMock(return_value={"component": "services", "status": "ok", "message": "ok"})
            sd.check_schedule = AsyncMock(return_value={"component": "schedule", "status": "ok", "message": "ok"})
            result = await sd.run_full_check()

        assert "overall_status" in result
        assert "checks" in result

    def test_add_alert_stores_alert(self, tmp_path):
        sd = SelfDiagnosis(store_path=tmp_path / "h.json")
        sd._add_alert("disk", "warning", "Disk full")
        alerts = sd.get_alerts()
        assert len(alerts) == 1
        assert alerts[0]["component"] == "disk"
        assert alerts[0]["severity"] == "warning"

    def test_get_alerts_filters_by_severity(self, tmp_path):
        sd = SelfDiagnosis(store_path=tmp_path / "h.json")
        sd._add_alert("mem", "critical", "high usage")
        sd._add_alert("disk", "warning", "disk low")
        sd._add_alert("cpu", "critical", "cpu high")
        crits = sd.get_alerts(severity="critical")
        assert len(crits) == 2
        warns = sd.get_alerts(severity="warning")
        assert len(warns) == 1

    @pytest.mark.asyncio
    async def test_auto_fix_unknown_alert(self, tmp_path):
        sd = SelfDiagnosis(store_path=tmp_path / "h.json")
        result = await sd.auto_fix("nonexistent_alert_id")
        assert result["success"] is False

    @pytest.mark.asyncio
    async def test_self_heal_no_errors(self, tmp_path):
        sd = SelfDiagnosis(store_path=tmp_path / "h.json")
        # check_code_health returns no errors
        sd.check_code_health = AsyncMock(return_value={"value": {"errors": []}})
        result = await sd.self_heal()
        assert result["status"] == "ok"
        assert result["errors_found"] == 0
