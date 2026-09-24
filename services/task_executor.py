"""Autonomous Task Execution — goal → LLM plan → tool loop."""
import asyncio
import json
import time
import uuid
from typing import Any, Dict, List, Optional

from services.llm_gateway import llm_gateway
from services.tool_registry import tool_registry

MAX_STEPS = 8


class TaskExecutor:
    def __init__(self):
        self.history: List[Dict] = []

    async def plan(self, goal: str) -> List[Dict]:
        tools = list(tool_registry._tools.keys())[:40]
        prompt = (
            f"Goal: {goal}\n"
            f"Available tools: {', '.join(tools)}\n"
            "Create a short execution plan. Return ONLY a JSON array of steps, max "
            f"{MAX_STEPS}, each: {{\"tool\": \"tool_name\", \"args\": {{...}}, \"desc\": \"...\"}}.\n"
            "If no tool fits, use tool \"llm\" with args {{\"task\": \"...\"}}."
        )
        raw = await llm_gateway.generate(prompt, temperature=0.3)
        if not raw:
            return [{"tool": "llm", "args": {"task": goal}, "desc": "Direct answer attempt"}]
        try:
            cleaned = raw.strip()
            if cleaned.startswith("```"):
                cleaned = cleaned.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
            start, end = cleaned.find("["), cleaned.rfind("]")
            if start >= 0 and end > start:
                steps = json.loads(cleaned[start:end + 1])
                if isinstance(steps, list) and steps:
                    return steps[:MAX_STEPS]
        except Exception:
            pass
        return [{"tool": "llm", "args": {"task": goal}, "desc": "Direct answer attempt"}]

    async def execute(self, goal: str, dry_run: bool = False) -> Dict:
        run_id = uuid.uuid4().hex[:10]
        if dry_run:
            steps = [{"tool": "llm", "args": {"task": goal}, "desc": "Planned (dry-run, no LLM)"}]
        else:
            try:
                steps = await asyncio.wait_for(self.plan(goal), timeout=20.0)
            except (asyncio.TimeoutError, Exception):
                steps = [{"tool": "llm", "args": {"task": goal}, "desc": "Direct answer attempt"}]
        results = []
        ok = True
        for i, step in enumerate(steps):
            tool = step.get("tool", "llm")
            args = step.get("args") or step.get("params") or {}
            entry = {"i": i + 1, "tool": tool, "desc": step.get("desc", ""), "args": args}
            if dry_run:
                entry["status"] = "planned"
                results.append(entry)
                continue
            if tool == "llm":
                out = await llm_gateway.generate(str(args.get("task", goal)), temperature=0.5)
                entry["status"] = "done" if out else "failed"
                entry["output"] = (out or "")[:1000]
            else:
                res = await tool_registry.execute_tool(tool, args)
                entry["status"] = "done" if res.get("success", res.get("ok")) else "failed"
                entry["output"] = str(res.get("output") or res.get("result") or res)[:1000]
                if entry["status"] == "failed":
                    ok = False
            results.append(entry)
            if entry["status"] == "failed" and tool != "llm":
                break
        run = {
            "run_id": run_id,
            "goal": goal,
            "dry_run": dry_run,
            "success": ok if not dry_run else True,
            "steps": results,
            "timestamp": time.time(),
        }
        self.history.append(run)
        self.history = self.history[-50:]
        return run

    def get_history(self, limit: int = 20) -> List[Dict]:
        return list(reversed(self.history[-limit:]))


task_executor = TaskExecutor()
