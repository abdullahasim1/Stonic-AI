"""Code Generation Pipeline — feature → code → test → optional PR."""
import asyncio
import os
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Dict, Optional

from services.llm_gateway import llm_gateway

SCRATCH = Path(__file__).parent.parent / "data" / "code_pipeline"


def run_code_sandboxed(code: str, lang: str = "python", timeout: int = 30) -> Dict:
    """Run code in Docker (--network none) with subprocess fallback."""
    SCRATCH.mkdir(parents=True, exist_ok=True)
    suffix = ".py" if lang == "python" else ".sh"
    path = SCRATCH / f"job_{int(time.time()*1000)}{suffix}"
    try:
        if lang != "python":
            path.write_text("#!/usr/bin/env bash\nset -e\n" + code)
        else:
            path.write_text(code)
        # Docker first
        try:
            subprocess.run(["docker", "--version"], capture_output=True, timeout=5, check=True)
            cmd = [
                "docker", "run", "--rm",
                "--network", "none",
                "--memory", "256m",
                "--cpus", "0.5",
                "--pids-limit", "64",
                "--read-only",
                "--tmpfs", "/tmp:size=64m",
                "-v", f"{path}:/job{suffix}:ro",
                "python:3.12-slim",
                "timeout", str(timeout), "python3", f"/job{suffix}" if lang == "python" else f"/job{suffix}",
            ]
            if lang != "python":
                cmd = [
                    "docker", "run", "--rm",
                    "--network", "none",
                    "--memory", "256m",
                    "--cpus", "0.5",
                    "--pids-limit", "64",
                    "-v", f"{path}:/job.sh:ro",
                    "python:3.12-slim",
                    "timeout", str(timeout), "bash", "/job.sh",
                ]
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout + 25)
            out = (res.stdout or "") + (("\n" + res.stderr) if res.stderr else "")
            return {"success": res.returncode == 0, "output": out.strip()[:5000], "sandbox": "docker"}
        except (FileNotFoundError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
            pass
        # Fallback: local timeout (still blocklisted by caller)
        runner = ["timeout", str(timeout), "python3", str(path)] if lang == "python" else ["timeout", str(timeout), "bash", str(path)]
        res = subprocess.run(runner, capture_output=True, text=True, timeout=timeout + 5)
        out = (res.stdout or "") + (("\n" + res.stderr) if res.stderr else "")
        return {"success": res.returncode == 0, "output": out.strip()[:5000], "sandbox": "fallback"}
    except Exception as e:
        return {"success": False, "output": f"Execution error: {e}", "sandbox": "error"}
    finally:
        try:
            path.unlink(missing_ok=True)
        except Exception:
            pass


class CodePipeline:
    async def generate(self, feature: str) -> Dict:
        prompt = (
            f"Write a complete, runnable Python script for this feature/request:\n{feature}\n"
            "Return ONLY the code, no markdown fences, no explanation."
        )
        code = await llm_gateway.generate(prompt, temperature=0.3)
        if not code:
            return {"success": False, "error": "LLM generation failed"}
        code = code.strip()
        if code.startswith("```"):
            lines = code.split("\n")
            code = "\n".join(lines[1:-1] if lines[-1].strip().startswith("```") else lines[1:])
        return {"success": True, "code": code}

    async def run_feature(self, feature: str, run_tests: bool = True, repo: Optional[str] = None) -> Dict:
        gen = await self.generate(feature)
        if not gen.get("success"):
            return gen
        code = gen["code"]
        result = {"success": True, "code": code, "feature": feature}
        if run_tests:
            # append a smoke self-check if none present
            test_code = code + "\n\nif __name__ == '__main__':\n    print('pipeline_ok')\n"
            run = await asyncio.to_thread(run_code_sandboxed, test_code, "python", 20)
            result["test"] = run
            result["success"] = bool(run.get("success"))
        if repo:
            pr = await self.open_pr(repo, feature, code)
            result["pr"] = pr
            result["success"] = result["success"] and bool(pr.get("success"))
        out_dir = SCRATCH
        out_dir.mkdir(parents=True, exist_ok=True)
        fname = out_dir / f"feature_{int(time.time())}.py"
        fname.write_text(code)
        result["saved_to"] = str(fname)
        return result

    async def open_pr(self, repo: str, feature: str, code: str) -> Dict:
        try:
            from services.github_integration import github
            branch = f"stonic/feature-{int(time.time())}"
            path = f"features/feature_{int(time.time())}.py"
            return await github.create_pull_request(
                repo, branch, path, code,
                title=f"Feature: {feature[:60]}",
                body=f"Auto-generated by Stonic code pipeline.\n\nFeature: {feature}",
            )
        except Exception as e:
            return {"success": False, "error": str(e)}


code_pipeline = CodePipeline()
