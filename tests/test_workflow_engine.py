"""Tests for Workflow Engine — Multi-step Workflow Automation."""
import sys
import os
import json
import pytest
from pathlib import Path
from unittest.mock import patch, AsyncMock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.workflow_engine import WorkflowEngine


class TestWorkflowEngine:
    def test_init(self, tmp_path):
        store = tmp_path / "workflows.json"
        engine = WorkflowEngine(store_path=store)
        assert engine._store_path == store
        assert engine._workflows == {}

    def test_create_workflow(self, tmp_path):
        engine = WorkflowEngine(store_path=tmp_path / "w.json")
        steps = [{"name": "Step 1", "action": "llm", "params": {"prompt": "hi"}}]
        result = engine.create_workflow("Test WF", steps)
        assert result["success"] is True
        assert result["workflow"]["name"] == "Test WF"
        assert len(result["workflow"]["steps"]) == 1

    def test_list_workflows(self, tmp_path):
        engine = WorkflowEngine(store_path=tmp_path / "w.json")
        engine.create_workflow("WF A", [{"action": "llm"}])
        engine.create_workflow("WF B", [{"action": "llm"}])
        wfs = engine.list_workflows()
        assert len(wfs) == 2
        names = [w["name"] for w in wfs]
        assert "WF A" in names
        assert "WF B" in names

    def test_get_workflow(self, tmp_path):
        engine = WorkflowEngine(store_path=tmp_path / "w.json")
        res = engine.create_workflow("Get Me", [{"action": "llm"}])
        wf_id = res["workflow"]["id"]
        wf = engine.get_workflow(wf_id)
        assert wf is not None
        assert wf["name"] == "Get Me"

    def test_delete_workflow(self, tmp_path):
        engine = WorkflowEngine(store_path=tmp_path / "w.json")
        res = engine.create_workflow("Delete Me", [{"action": "llm"}])
        wf_id = res["workflow"]["id"]
        result = engine.delete_workflow(wf_id)
        assert result["success"] is True
        assert engine.get_workflow(wf_id) is None

    def test_toggle_workflow(self, tmp_path):
        engine = WorkflowEngine(store_path=tmp_path / "w.json")
        res = engine.create_workflow("Toggle", [{"action": "llm"}])
        wf_id = res["workflow"]["id"]
        result = engine.toggle_workflow(wf_id)
        assert result["success"] is True
        assert result["enabled"] is False
        result2 = engine.toggle_workflow(wf_id)
        assert result2["enabled"] is True

    def test_add_step(self, tmp_path):
        engine = WorkflowEngine(store_path=tmp_path / "w.json")
        res = engine.create_workflow("Add Step", [{"action": "llm"}])
        wf_id = res["workflow"]["id"]
        result = engine.add_step(wf_id, {"name": "New Step", "action": "tool_name"})
        assert result["success"] is True
        wf = engine.get_workflow(wf_id)
        assert len(wf["steps"]) == 2

    def test_evaluate_condition_equals(self, tmp_path):
        engine = WorkflowEngine(store_path=tmp_path / "w.json")
        result = engine._evaluate_condition(
            {"field": "status", "operator": "==", "value": "ok"},
            {"status": "ok"},
        )
        assert result["success"] is True
        assert result["result"] is True

    def test_evaluate_condition_gt(self, tmp_path):
        engine = WorkflowEngine(store_path=tmp_path / "w.json")
        result = engine._evaluate_condition(
            {"field": "count", "operator": ">", "value": 5},
            {"count": 10},
        )
        assert result["success"] is True
        assert result["result"] is True

    def test_substitute_replaces_placeholders(self, tmp_path):
        engine = WorkflowEngine(store_path=tmp_path / "w.json")
        context = {"step_results": {"step1": {"result": "hello"}}}
        result = engine._substitute("say {{step1}} world", context)
        assert result == "say hello world"

    @pytest.mark.asyncio
    async def test_run_workflow_not_found(self, tmp_path):
        engine = WorkflowEngine(store_path=tmp_path / "w.json")
        result = await engine.run_workflow("nonexistent_id")
        assert result["success"] is False
        assert "not found" in result["error"]
