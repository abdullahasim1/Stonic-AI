"""
Workflow Engine — Multi-step Workflow Automation
=================================================
Define workflows with dependency-based step execution. Steps can run tools,
call the LLM, or evaluate conditions. Parallel execution where dependencies
allow.

Persistence: data/workflows.json
"""

import asyncio
import json
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional
from dataclasses import dataclass, field, asdict
from datetime import datetime


@dataclass
class WorkflowStep:
    id: str
    name: str
    action: str  # tool_name, "llm", or "condition"
    params: Dict[str, Any] = field(default_factory=dict)
    depends_on: List[str] = field(default_factory=list)
    status: str = "pending"  # pending/running/completed/failed/skipped
    result: Any = None
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class WorkflowRun:
    id: str
    workflow_id: str
    started_at: str
    finished_at: Optional[str] = None
    status: str = "running"
    step_results: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class Workflow:
    id: str
    name: str
    description: str = ""
    steps: List[Dict[str, Any]] = field(default_factory=list)
    trigger: str = "manual"  # manual/schedule/event
    status: str = "active"  # active/disabled
    enabled: bool = True
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    last_run: Optional[str] = None
    run_count: int = 0
    runs: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        return d


class WorkflowEngine:
    """Multi-step workflow automation with dependency resolution."""

    def __init__(self, store_path: Optional[Path] = None):
        self._store_path = store_path or Path(__file__).parent.parent / "data" / "workflows.json"
        self._workflows: Dict[str, Dict[str, Any]] = {}
        self._load()

    # ── Persistence ─────────────────────────────────────────────────────────

    def _load(self) -> None:
        try:
            if self._store_path.exists():
                data = json.loads(self._store_path.read_text())
                self._workflows = data.get("workflows", {})
        except Exception as e:
            print(f"[WorkflowEngine] load note: {e}")
            self._workflows = {}

    def _save(self) -> None:
        try:
            self._store_path.parent.mkdir(exist_ok=True)
            tmp = self._store_path.with_suffix(".tmp")
            tmp.write_text(json.dumps({"workflows": self._workflows}, indent=2, ensure_ascii=False))
            tmp.replace(self._store_path)
        except Exception as e:
            print(f"[WorkflowEngine] save note: {e}")

    # ── Tool execution helper ───────────────────────────────────────────────

    async def _execute_tool(self, tool_name: str, params: Dict[str, Any]) -> Any:
        """Execute a registered tool through the agent orchestrator."""
        try:
            from services.agent_orchestrator import agent_orchestrator
            from services.tool_registry import tool_registry
            if tool_registry.has_tool(tool_name):
                result = await tool_registry.execute_tool(tool_name, params)
                return {"success": True, "result": result}
            return {"success": False, "error": f"Unknown tool: {tool_name}"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def _execute_llm(self, params: Dict[str, Any]) -> Any:
        """Execute an LLM call."""
        try:
            from services.llm_gateway import llm_gateway
            prompt = params.get("prompt", "")
            raw = await llm_gateway.generate_content(prompt, temperature=params.get("temperature", 0.7))
            return {"success": True, "result": raw}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _evaluate_condition(self, params: Dict[str, Any], context: Dict[str, Any]) -> Any:
        """Evaluate a condition against the current context."""
        condition = params.get("condition", "")
        field_name = params.get("field", "")
        operator = params.get("operator", "==")
        expected = params.get("value")

        actual = context.get(field_name) or context.get("step_results", {}).get(field_name, {}).get("result")
        if actual is None:
            return {"success": False, "error": f"Field '{field_name}' not found in context"}

        try:
            if operator == "==" and actual == expected:
                return {"success": True, "result": True}
            elif operator == "!=" and actual != expected:
                return {"success": True, "result": True}
            elif operator == ">" and float(actual) > float(expected):
                return {"success": True, "result": True}
            elif operator == "<" and float(actual) < float(expected):
                return {"success": True, "result": True}
            elif operator == ">=" and float(actual) >= float(expected):
                return {"success": True, "result": True}
            elif operator == "<=" and float(actual) <= float(expected):
                return {"success": True, "result": True}
            elif operator == "contains" and str(expected) in str(actual):
                return {"success": True, "result": True}
            elif operator == "not_contains" and str(expected) not in str(actual):
                return {"success": True, "result": True}
            else:
                return {"success": True, "result": False}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ── Core API ────────────────────────────────────────────────────────────

    def create_workflow(
        self,
        name: str,
        steps: List[Dict[str, Any]],
        trigger: str = "manual",
        description: str = "",
    ) -> Dict[str, Any]:
        """Define a new workflow."""
        wf_id = uuid.uuid4().hex[:10]
        workflow_steps = []
        for s in steps:
            step_id = s.get("id") or uuid.uuid4().hex[:8]
            workflow_steps.append({
                "id": step_id,
                "name": s.get("name", f"Step {step_id}"),
                "action": s.get("action", "llm"),
                "params": s.get("params", {}),
                "depends_on": s.get("depends_on", []),
                "status": "pending",
                "result": None,
                "error": None,
            })

        wf = Workflow(
            id=wf_id,
            name=name,
            description=description,
            steps=workflow_steps,
            trigger=trigger,
        ).to_dict()

        self._workflows[wf_id] = wf
        self._save()
        return {"success": True, "workflow": wf}

    async def run_workflow(
        self,
        workflow_id: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Execute a workflow, respecting step dependencies. Parallel where possible."""
        wf = self._workflows.get(workflow_id)
        if not wf:
            return {"success": False, "error": "Workflow not found"}

        if not wf.get("enabled", True):
            return {"success": False, "error": "Workflow is disabled"}

        run_id = uuid.uuid4().hex[:8]
        run = WorkflowRun(
            id=run_id,
            workflow_id=workflow_id,
            started_at=datetime.now().isoformat(),
        ).to_dict()

        ctx = dict(context or {})
        ctx["workflow_id"] = workflow_id
        ctx["step_results"] = {}

        # Reset step statuses
        for step in wf["steps"]:
            step["status"] = "pending"
            step["result"] = None
            step["error"] = None

        steps_map = {s["id"]: s for s in wf["steps"]}
        completed: set = set()
        failed = False

        try:
            while len(completed) < len(wf["steps"]):
                # Find steps whose deps are satisfied
                ready = []
                for step in wf["steps"]:
                    if step["id"] in completed or step["status"] != "pending":
                        continue
                    deps_met = all(d in completed for d in step.get("depends_on", []))
                    if deps_met:
                        ready.append(step)

                if not ready:
                    # Check if all done or stuck
                    if not failed:
                        # All remaining have missing deps or completed
                        break
                    else:
                        # Propagate skipped to remaining
                        for step in wf["steps"]:
                            if step["status"] == "pending":
                                step["status"] = "skipped"
                                step["error"] = "Skipped due to upstream failure"
                        break

                # Execute ready steps in parallel
                async def _run_one(step: Dict[str, Any]) -> None:
                    step["status"] = "running"
                    result = await self.execute_single_step(step, ctx)
                    step["result"] = result.get("result")
                    step["error"] = result.get("error")
                    step["status"] = "completed" if result.get("success", False) else "failed"
                    ctx["step_results"][step["id"]] = {"result": step["result"], "status": step["status"]}

                try:
                    await asyncio.gather(*[_run_one(s) for s in ready])
                except Exception as e:
                    for s in ready:
                        if s["status"] == "running":
                            s["status"] = "failed"
                            s["error"] = str(e)
                            failed = True

                for s in ready:
                    completed.add(s["id"])
                    if s["status"] == "failed":
                        failed = True

        except asyncio.CancelledError:
            run["status"] = "cancelled"
            raise
        except Exception as e:
            run["status"] = "failed"
            run["error"] = str(e)

        # Determine final status
        statuses = [s["status"] for s in wf["steps"]]
        if all(s == "completed" for s in statuses):
            run["status"] = "completed"
        elif any(s == "failed" for s in statuses):
            run["status"] = "failed"
        else:
            run["status"] = "partial"

        run["finished_at"] = datetime.now().isoformat()
        run["step_results"] = {s["id"]: {"result": s["result"], "status": s["status"], "error": s.get("error")} for s in wf["steps"]}

        # Update workflow
        wf["last_run"] = run["finished_at"]
        wf["run_count"] = wf.get("run_count", 0) + 1
        if not wf.get("runs"):
            wf["runs"] = []
        wf["runs"].append(run)
        # Keep last 20 runs
        wf["runs"] = wf["runs"][-20:]

        self._save()
        return {"success": run["status"] in ("completed",), "run": run}

    async def execute_single_step(
        self,
        step: Dict[str, Any],
        context: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Execute a single workflow step."""
        action = step.get("action", "")
        params = dict(step.get("params", {}))

        # Substitute context variables in params
        params = self._substitute(params, context)

        try:
            if action == "llm":
                return await self._execute_llm(params)
            elif action == "condition":
                return self._evaluate_condition(params, context)
            elif action in ("wait", "sleep"):
                seconds = params.get("seconds", 1)
                await asyncio.sleep(min(float(seconds), 300))
                return {"success": True, "result": f"Waited {seconds}s"}
            else:
                # Treat as tool name
                return await self._execute_tool(action, params)
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _substitute(self, obj: Any, context: Dict[str, Any]) -> Any:
        """Replace {{key}} placeholders in strings with context values."""
        if isinstance(obj, str):
            import re
            def _replace(match):
                key = match.group(1).strip()
                val = context.get("step_results", {}).get(key, {}).get("result", context.get(key, ""))
                return str(val) if val is not None else match.group(0)
            return re.sub(r"\{\{(.+?)\}\}", _replace, obj)
        elif isinstance(obj, dict):
            return {k: self._substitute(v, context) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._substitute(item, context) for item in obj]
        return obj

    def list_workflows(self) -> List[Dict[str, Any]]:
        """List all workflows (summary)."""
        out = []
        for wf in self._workflows.values():
            out.append({
                "id": wf["id"],
                "name": wf["name"],
                "description": wf.get("description", ""),
                "trigger": wf.get("trigger", "manual"),
                "status": wf.get("status", "active"),
                "enabled": wf.get("enabled", True),
                "step_count": len(wf.get("steps", [])),
                "run_count": wf.get("run_count", 0),
                "last_run": wf.get("last_run"),
                "created_at": wf.get("created_at"),
            })
        return out

    def get_workflow(self, workflow_id: str) -> Optional[Dict[str, Any]]:
        """Get full workflow details including run history."""
        wf = self._workflows.get(workflow_id)
        if not wf:
            return None
        return dict(wf)

    def delete_workflow(self, workflow_id: str) -> Dict[str, Any]:
        """Delete a workflow."""
        wf = self._workflows.pop(workflow_id, None)
        if not wf:
            return {"success": False, "error": "Workflow not found"}
        self._save()
        return {"success": True, "deleted": wf.get("name", workflow_id)}

    def toggle_workflow(self, workflow_id: str) -> Dict[str, Any]:
        """Enable or disable a workflow."""
        wf = self._workflows.get(workflow_id)
        if not wf:
            return {"success": False, "error": "Workflow not found"}
        wf["enabled"] = not wf.get("enabled", True)
        wf["status"] = "active" if wf["enabled"] else "disabled"
        self._save()
        return {"success": True, "enabled": wf["enabled"]}

    def add_step(self, workflow_id: str, step_data: Dict[str, Any]) -> Dict[str, Any]:
        """Add a step to an existing workflow."""
        wf = self._workflows.get(workflow_id)
        if not wf:
            return {"success": False, "error": "Workflow not found"}

        step_id = step_data.get("id") or uuid.uuid4().hex[:8]
        step = {
            "id": step_id,
            "name": step_data.get("name", f"Step {step_id}"),
            "action": step_data.get("action", "llm"),
            "params": step_data.get("params", {}),
            "depends_on": step_data.get("depends_on", []),
            "status": "pending",
            "result": None,
            "error": None,
        }
        wf["steps"].append(step)
        self._save()
        return {"success": True, "step": step}

    def get_run_history(self, workflow_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get run history, optionally filtered by workflow."""
        runs = []
        wfs = [self._workflows[workflow_id]] if workflow_id and workflow_id in self._workflows else self._workflows.values()
        for wf in wfs:
            for run in wf.get("runs", []):
                runs.append({**run, "workflow_name": wf.get("name", "")})
        runs.sort(key=lambda r: r.get("started_at", ""), reverse=True)
        return runs[:50]


# Global singleton
workflow_engine = WorkflowEngine()
