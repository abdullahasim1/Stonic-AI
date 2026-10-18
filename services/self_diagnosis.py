"""
Self-Diagnosis — System Health Monitoring + Alerts
====================================================
Continuously monitor all subsystems: memory, disk, CPU, API keys, network,
backend services. Generate alerts with severity levels and attempt auto-fix.

Persistence: data/health.json
"""

import asyncio
import json
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional
from dataclasses import dataclass, field, asdict
from datetime import datetime


@dataclass
class HealthCheck:
    component: str
    status: str  # ok/warning/critical
    message: str
    last_check: str = field(default_factory=lambda: datetime.now().isoformat())
    value: Any = None
    threshold: Any = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class SelfDiagnosis:
    """System health monitoring and alerting."""

    def __init__(self, store_path: Optional[Path] = None):
        self._store_path = store_path or Path(__file__).parent.parent / "data" / "health.json"
        self._checks: Dict[str, Dict[str, Any]] = {}
        self._alerts: List[Dict[str, Any]] = []
        self._start_time = time.time()
        self._load()

    # ── Persistence ─────────────────────────────────────────────────────────

    def _load(self) -> None:
        try:
            if self._store_path.exists():
                data = json.loads(self._store_path.read_text())
                self._checks = data.get("checks", {})
                self._alerts = data.get("alerts", [])
        except Exception as e:
            print(f"[SelfDiagnosis] load note: {e}")
            self._checks = {}
            self._alerts = []

    def _save(self) -> None:
        try:
            self._store_path.parent.mkdir(exist_ok=True)
            tmp = self._store_path.with_suffix(".tmp")
            tmp.write_text(json.dumps({
                "checks": self._checks,
                "alerts": self._alerts[-100:],
            }, indent=2, ensure_ascii=False))
            tmp.replace(self._store_path)
        except Exception as e:
            print(f"[SelfDiagnosis] save note: {e}")

    def _add_alert(self, component: str, severity: str, message: str, details: Optional[Dict[str, Any]] = None) -> None:
        alert = {
            "id": f"alert_{int(time.time())}_{component}",
            "component": component,
            "severity": severity,
            "message": message,
            "details": details or {},
            "created_at": datetime.now().isoformat(),
            "resolved": False,
        }
        self._alerts.append(alert)
        self._alerts = self._alerts[-100:]

    # ── Individual Checks ───────────────────────────────────────────────────

    async def check_memory(self) -> Dict[str, Any]:
        """Check RAM usage."""
        try:
            with open("/proc/meminfo") as f:
                lines = f.readlines()
            mem = {}
            for line in lines:
                parts = line.split()
                if len(parts) >= 2:
                    key = parts[0].rstrip(":")
                    mem[key] = int(parts[1])

            total = mem.get("MemTotal", 0)
            available = mem.get("MemAvailable", mem.get("MemFree", 0))
            used = total - available
            usage_pct = (used / total * 100) if total > 0 else 0

            status = "ok"
            message = f"Memory: {usage_pct:.1f}% used ({used // 1024}MB / {total // 1024}MB)"
            if usage_pct > 90:
                status = "critical"
                self._add_alert("memory", "critical", f"Memory usage critical: {usage_pct:.1f}%")
            elif usage_pct > 75:
                status = "warning"
                self._add_alert("memory", "warning", f"Memory usage high: {usage_pct:.1f}%")

            check = HealthCheck(
                component="memory",
                status=status,
                message=message,
                value=round(usage_pct, 1),
                threshold=75,
            ).to_dict()
            self._checks["memory"] = check
            return check
        except Exception as e:
            check = HealthCheck(component="memory", status="critical", message=f"Check failed: {e}").to_dict()
            self._checks["memory"] = check
            return check

    async def check_disk(self) -> Dict[str, Any]:
        """Check disk space."""
        try:
            stat = os.statvfs("/")
            total = stat.f_blocks * stat.f_frsize
            free = stat.f_bavail * stat.f_frsize
            used = total - free
            usage_pct = (used / total * 100) if total > 0 else 0

            status = "ok"
            message = f"Disk: {usage_pct:.1f}% used ({used // (1024**3)}GB / {total // (1024**3)}GB)"
            if usage_pct > 95:
                status = "critical"
                self._add_alert("disk", "critical", f"Disk usage critical: {usage_pct:.1f}%")
            elif usage_pct > 85:
                status = "warning"
                self._add_alert("disk", "warning", f"Disk usage high: {usage_pct:.1f}%")

            check = HealthCheck(
                component="disk",
                status=status,
                message=message,
                value=round(usage_pct, 1),
                threshold=85,
            ).to_dict()
            self._checks["disk"] = check
            return check
        except Exception as e:
            check = HealthCheck(component="disk", status="critical", message=f"Check failed: {e}").to_dict()
            self._checks["disk"] = check
            return check

    async def check_cpu(self) -> Dict[str, Any]:
        """Check CPU load."""
        try:
            with open("/proc/loadavg") as f:
                parts = f.read().split()
            load1 = float(parts[0])
            load5 = float(parts[1])
            load15 = float(parts[2])

            cpu_count = os.cpu_count() or 1
            load_pct = (load5 / cpu_count) * 100

            status = "ok"
            message = f"CPU load: {load1}/{load5}/{load15} ({cpu_count} cores)"
            if load_pct > 100:
                status = "critical"
                self._add_alert("cpu", "critical", f"CPU overloaded: {load_pct:.0f}%")
            elif load_pct > 70:
                status = "warning"
                self._add_alert("cpu", "warning", f"CPU load high: {load_pct:.0f}%")

            check = HealthCheck(
                component="cpu",
                status=status,
                message=message,
                value=round(load5, 2),
                threshold=70,
            ).to_dict()
            self._checks["cpu"] = check
            return check
        except Exception as e:
            check = HealthCheck(component="cpu", status="critical", message=f"Check failed: {e}").to_dict()
            self._checks["cpu"] = check
            return check

    async def check_api_keys(self) -> Dict[str, Any]:
        """Verify all configured API keys are present."""
        try:
            from services.config import config
            key_status = {}
            all_keys = {
                "GEMINI": config.api_keys.GEMINI_API_KEY,
                "GROQ": config.api_keys.GROQ_API_KEY,
                "OPENAI": config.api_keys.OPENAI_API_KEY,
                "ELEVENLABS": config.api_keys.ELEVENLABS_API_KEY,
                "TAVILY": config.api_keys.TAVILY_API_KEY,
                "TELEGRAM": config.api_keys.TELEGRAM_BOT_TOKEN,
                "OPENWEATHER": config.api_keys.OPENWEATHER_API_KEY,
                "NEWS_API": config.api_keys.NEWS_API_KEY,
                "GOOGLE_MAPS": config.api_keys.GOOGLE_MAPS_API_KEY,
                "SPOTIFY": config.api_keys.SPOTIFY_CLIENT_ID,
                "GITHUB": config.api_keys.GITHUB_TOKEN,
                "NOTION": config.api_keys.NOTION_TOKEN,
            }
            missing = []
            present = []
            for name, val in all_keys.items():
                if val:
                    present.append(name)
                    key_status[name] = "present"
                else:
                    missing.append(name)
                    key_status[name] = "missing"

            total = len(all_keys)
            found = len(present)
            status = "ok" if found >= total * 0.5 else "warning"
            if found == 0:
                status = "critical"

            message = f"API keys: {found}/{total} configured"
            if missing:
                message += f" (missing: {', '.join(missing[:5])})"
                if len(missing) > 5:
                    message += f" +{len(missing)-5} more"

            check = HealthCheck(
                component="api_keys",
                status=status,
                message=message,
                value=key_status,
                threshold=f"{total} keys",
            ).to_dict()
            self._checks["api_keys"] = check
            return check
        except Exception as e:
            check = HealthCheck(component="api_keys", status="warning", message=f"Check failed: {e}").to_dict()
            self._checks["api_keys"] = check
            return check

    async def check_network(self) -> Dict[str, Any]:
        """Check internet connectivity and latency."""
        try:
            import httpx
            start = time.time()
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get("https://httpbin.org/ip")
                latency_ms = (time.time() - start) * 1000

            if resp.status_code == 200:
                status = "ok"
                message = f"Network: connected (latency: {latency_ms:.0f}ms)"
                if latency_ms > 2000:
                    status = "warning"
                    message = f"Network: slow connection ({latency_ms:.0f}ms)"
                    self._add_alert("network", "warning", f"High network latency: {latency_ms:.0f}ms")
            else:
                status = "warning"
                message = f"Network: unexpected response {resp.status_code}"
                latency_ms = 9999

            check = HealthCheck(
                component="network",
                status=status,
                message=message,
                value=round(latency_ms, 0),
                threshold=2000,
            ).to_dict()
            self._checks["network"] = check
            return check
        except Exception as e:
            check = HealthCheck(
                component="network",
                status="critical",
                message=f"Network: unreachable ({e})",
                value=0,
                threshold=2000,
            ).to_dict()
            self._checks["network"] = check
            self._add_alert("network", "critical", "Network unreachable")
            return check

    async def check_services(self) -> Dict[str, Any]:
        """Check backend services health."""
        services = {}
        status = "ok"
        issues = []

        # Check local LLM (URL from config — FREE_LLM_BASE_URL env)
        try:
            import httpx
            from services.config import config
            llm_models_url = config.api_endpoints.FREE_LLM_BASE_URL.rstrip("/") + "/models"
            async with httpx.AsyncClient(timeout=3.0) as client:
                resp = await client.get(llm_models_url)
                services["local_llm"] = "ok" if resp.status_code == 200 else "error"
        except Exception:
            services["local_llm"] = "offline"
            issues.append("local_llm offline")

        # Check main server (port from config — SERVER_PORT env)
        try:
            import httpx
            from services.config import config
            health_url = f"http://127.0.0.1:{config.defaults.SERVER_PORT}/health"
            async with httpx.AsyncClient(timeout=3.0) as client:
                resp = await client.get(health_url)
                services["main_server"] = "ok" if resp.status_code == 200 else "error"
        except Exception:
            services["main_server"] = "offline"
            issues.append("main_server offline")

        # Check database
        try:
            db_path = Path(__file__).parent.parent / "data" / "jarvis_memory.db"
            services["database"] = "ok" if db_path.exists() else "missing"
            if services["database"] == "missing":
                issues.append("database file missing")
        except Exception:
            services["database"] = "error"
            issues.append("database check error")

        if issues:
            status = "warning" if len(issues) < 3 else "critical"
            for issue in issues:
                self._add_alert("services", "warning", issue)

        message = f"Services: {len([v for v in services.values() if v == 'ok'])}/{len(services)} healthy"
        if issues:
            message += f" ({', '.join(issues[:3])})"

        check = HealthCheck(
            component="services",
            status=status,
            message=message,
            value=services,
            threshold="all healthy",
        ).to_dict()
        self._checks["services"] = check
        return check

    async def check_schedule(self) -> Dict[str, Any]:
        """Check upcoming routine health."""
        try:
            from services.routine_engine import routine_engine
            status_info = routine_engine.get_status()
            total = status_info.get("total", 0)
            enabled = status_info.get("enabled", 0)

            status = "ok"
            message = f"Routines: {enabled}/{total} active"
            if total == 0:
                message = "No routines configured"

            check = HealthCheck(
                component="schedule",
                status=status,
                message=message,
                value=status_info,
                threshold="configured",
            ).to_dict()
            self._checks["schedule"] = check
            return check
        except Exception as e:
            check = HealthCheck(component="schedule", status="warning", message=f"Check failed: {e}").to_dict()
            self._checks["schedule"] = check
            return check

    # ── Code-Level Checks ───────────────────────────────────────────────────

    async def check_code_health(self) -> Dict[str, Any]:
        """Scan own Python modules for import/syntax errors."""
        import importlib
        import py_compile
        from pathlib import Path as _P

        base = _P(__file__).parent.parent
        modules = {
            "memory_db": "agents/memory_db.py",
            "jarvis_agent": "agents/jarvis_agent.py",
            "soul_engine": "agents/soul_engine.py",
            "skill_registry": "agents/skill_registry.py",
            "episodic_memory": "agents/episodic_memory.py",
            "cognitive_learner": "agents/cognitive_learner.py",
            "self_diagnosis": "services/self_diagnosis.py",
            "llm_gateway": "services/llm_gateway.py",
            "vault_manager": "services/vault_manager.py",
        }
        errors = []
        warnings = []
        checked = 0

        # 1) Syntax check via py_compile (no execution)
        for mod_name, rel_path in modules.items():
            fpath = base / rel_path
            if not fpath.exists():
                warnings.append(f"{mod_name}: file missing ({rel_path})")
                continue
            checked += 1
            try:
                py_compile.compile(str(fpath), doraise=True)
            except py_compile.PyCompileError as e:
                errors.append({"module": mod_name, "error": str(e), "file": rel_path})

        # 2) Import check for critical modules (shallow — catches circular/missing deps)
        critical_imports = [
            "agents.memory_db",
            "agents.skill_registry",
            "services.self_diagnosis",
        ]
        for imp in critical_imports:
            try:
                importlib.import_module(imp)
            except Exception as e:
                errors.append({"module": imp, "error": f"Import failed: {e}"})

        status = "ok"
        if errors:
            status = "critical"
        elif warnings:
            status = "warning"

        message = f"Code: {checked} files syntax-checked, {len(errors)} errors, {len(warnings)} warnings"
        check = HealthCheck(
            component="code",
            status=status,
            message=message,
            value={"errors": errors, "warnings": warnings},
            threshold=0,
        ).to_dict()
        self._checks["code"] = check
        if errors:
            self._add_alert("code", "critical", f"{len(errors)} code errors found", {"errors": errors})
        return check

    # ── Aggregate Methods ───────────────────────────────────────────────────

    # ── Self-Healing: Detect → Analyze → Fix ────────────────────────────────

    async def analyze_and_fix(self, error: Dict[str, Any]) -> Dict[str, Any]:
        """Read the buggy file, send error to LLM, return fix suggestion."""
        from pathlib import Path as _P
        base = _P(__file__).parent.parent
        rel_path = error.get("file", "")
        module = error.get("module", "")
        err_msg = error.get("error", "")

        if not rel_path:
            return {"success": False, "error": "No file path in error"}

        fpath = base / rel_path
        if not fpath.exists():
            return {"success": False, "error": f"File not found: {rel_path}"}

        try:
            code = fpath.read_text(errors="replace")
        except Exception as e:
            return {"success": False, "error": f"Cannot read file: {e}"}

        # Truncate large files to avoid token limits
        if len(code) > 8000:
            code = code[:8000] + "\n# ... truncated ..."

        prompt = (
            "You are a Python bug fixer. Analyze this error and provide the fix.\n\n"
            f"FILE: {rel_path}\n"
            f"MODULE: {module}\n"
            f"ERROR: {err_msg}\n\n"
            "SOURCE CODE:\n```python\n" + code + "\n```\n\n"
            "Return JSON with:\n"
            "- explanation: what's wrong (1-2 sentences)\n"
            "- fix_description: what to change\n"
            "- fixed_code: the COMPLETE fixed file content (not a diff)\n"
            "- confidence: 0.0-1.0\n"
            "- risk: low/medium/high (how safe is this fix)\n"
        )

        try:
            from services.llm_gateway import llm_gateway
            response = await llm_gateway.generate(prompt, temperature=0.2)
        except Exception as e:
            return {"success": False, "error": f"LLM call failed: {e}"}

        if not response:
            return {"success": False, "error": "LLM returned empty response"}

        # Parse LLM response
        import json
        import re
        # Try to extract JSON from response
        json_match = re.search(r'\{[\s\S]*\}', response)
        if not json_match:
            return {"success": False, "error": "LLM response not JSON", "raw_response": response[:500]}

        try:
            fix = json.loads(json_match.group())
        except json.JSONDecodeError:
            return {"success": False, "error": "Invalid JSON in LLM response", "raw_response": response[:500]}

        return {
            "success": True,
            "file": rel_path,
            "module": module,
            "explanation": fix.get("explanation", ""),
            "fix_description": fix.get("fix_description", ""),
            "fixed_code": fix.get("fixed_code", ""),
            "confidence": fix.get("confidence", 0.0),
            "risk": fix.get("risk", "medium"),
            "original_error": err_msg,
        }

    async def apply_fix(self, file_path: str, fixed_code: str, backup: bool = True) -> Dict[str, Any]:
        """Apply a fix to a file (with backup)."""
        from pathlib import Path as _P
        base = _P(__file__).parent.parent
        fpath = base / file_path

        if not fpath.exists():
            return {"success": False, "error": f"File not found: {file_path}"}

        if not fixed_code.strip():
            return {"success": False, "error": "Empty fix code"}

        try:
            # Backup original
            if backup:
                backup_path = fpath.with_suffix(f"{fpath.suffix}.bak")
                backup_path.write_text(fpath.read_text(errors="replace"))

            # Validate syntax before writing
            import py_compile
            import tempfile
            with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as tmp:
                tmp.write(fixed_code)
                tmp_path = tmp.name
            try:
                py_compile.compile(tmp_path, doraise=True)
            except py_compile.PyCompileError as e:
                return {"success": False, "error": f"Fixed code has syntax errors: {e}"}
            finally:
                import os
                os.unlink(tmp_path)

            # Apply
            fpath.write_text(fixed_code)

            # Verify it imports
            import importlib
            import sys
            mod_name = file_path.replace('/', '.').replace('\\', '.').replace('.py', '')
            if mod_name.startswith('.'):
                mod_name = mod_name[1:]
            # Remove cached version
            sys.modules.pop(mod_name, None)
            try:
                importlib.import_module(mod_name)
            except Exception as e:
                # Rollback
                if backup:
                    backup_path = fpath.with_suffix(f"{fpath.suffix}.bak")
                    if backup_path.exists():
                        fpath.write_text(backup_path.read_text())
                return {"success": False, "error": f"Import failed after fix, rolled back: {e}"}

            return {"success": True, "message": f"Fix applied to {file_path}", "backup": str(fpath.with_suffix(f"{fpath.suffix}.bak")) if backup else None}

        except Exception as e:
            return {"success": False, "error": f"Apply failed: {e}"}

    async def self_heal(self) -> Dict[str, Any]:
        """Full self-heal cycle: detect → analyze → suggest fixes."""
        # 1. Detect
        code_check = await self.check_code_health()
        errors = code_check.get("value", {}).get("errors", [])

        if not errors:
            return {"status": "ok", "message": "No code errors found", "errors_found": 0, "fixes": []}

        # 2. Analyze each error (max 5 to avoid token burn)
        fixes = []
        for err in errors[:5]:
            result = await self.analyze_and_fix(err)
            fixes.append(result)

        return {
            "status": "healed" if any(f.get("success") for f in fixes) else "failed",
            "errors_found": len(errors),
            "fixes": fixes,
            "message": f"{len([f for f in fixes if f.get('success')])}/{len(fixes)} fixes generated",
        }

    # ── Aggregate Methods (original) ────────────────────────────────────────

    async def run_full_check(self) -> Dict[str, Any]:
        """Run all health checks and return summary."""
        checks = await asyncio.gather(
            self.check_memory(),
            self.check_disk(),
            self.check_cpu(),
            self.check_api_keys(),
            self.check_network(),
            self.check_services(),
            self.check_schedule(),
            self.check_code_health(),
            return_exceptions=True,
        )

        results = {}
        worst = "ok"
        for check in checks:
            if isinstance(check, Exception):
                continue
            if isinstance(check, dict):
                comp = check.get("component", "unknown")
                results[comp] = check
                s = check.get("status", "ok")
                if s == "critical" or (s == "warning" and worst != "critical"):
                    worst = s

        self._save()
        return {
            "overall_status": worst,
            "checks": results,
            "checked_at": datetime.now().isoformat(),
            "alerts_count": len([a for a in self._alerts if not a.get("resolved")]),
        }

    def get_health_report(self) -> Dict[str, Any]:
        """Get full health report from last checks."""
        worst = "ok"
        for check in self._checks.values():
            s = check.get("status", "ok")
            if s == "critical":
                worst = "critical"
                break
            elif s == "warning":
                worst = "warning"

        return {
            "overall_status": worst,
            "checks": dict(self._checks),
            "alerts": [a for a in self._alerts if not a.get("resolved")][-10:],
            "uptime_seconds": round(time.time() - self._start_time, 0),
        }

    def get_alerts(self, severity: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get active alerts, optionally filtered by severity."""
        active = [a for a in self._alerts if not a.get("resolved")]
        if severity:
            active = [a for a in active if a.get("severity") == severity]
        return active[-50:]

    async def auto_fix(self, alert_id: str) -> Dict[str, Any]:
        """Attempt auto-remediation for an alert."""
        alert = None
        for a in self._alerts:
            if a["id"] == alert_id:
                alert = a
                break

        if not alert:
            return {"success": False, "error": "Alert not found"}
        if alert.get("resolved"):
            return {"success": False, "error": "Alert already resolved"}

        component = alert.get("component", "")
        severity = alert.get("severity", "")
        fix_attempted = False

        if component == "disk" and severity in ("warning", "critical"):
            try:
                import subprocess
                # Clear temp files
                subprocess.run(["find", "/tmp", "-type", "f", "-mtime", "+1", "-delete"],
                             capture_output=True, timeout=10)
                # Clear package manager cache
                subprocess.run(["apt-get", "clean"], capture_output=True, timeout=10)
                fix_attempted = True
            except Exception:
                pass

        elif component == "memory":
            try:
                import subprocess
                # Drop caches
                subprocess.run(["sync"], capture_output=True, timeout=5)
                with open("/proc/sys/vm/drop_caches", "w") as f:
                    f.write("3")
                fix_attempted = True
            except Exception:
                pass

        elif component == "network":
            try:
                import subprocess
                subprocess.run(["ping", "-c", "1", "8.8.8.8"], capture_output=True, timeout=5)
                fix_attempted = True
            except Exception:
                pass

        if fix_attempted:
            # Re-check after fix
            recheck = None
            if component == "memory":
                recheck = await self.check_memory()
            elif component == "disk":
                recheck = await self.check_disk()
            elif component == "network":
                recheck = await self.check_network()

            if recheck and recheck.get("status") in ("ok", "warning"):
                alert["resolved"] = True
                alert["resolved_at"] = datetime.now().isoformat()
                self._save()
                return {"success": True, "message": f"Auto-fix applied for {component}", "recheck": recheck}

        return {"success": False, "message": f"Auto-fix attempted for {component} — recheck needed", "fix_attempted": fix_attempted}

    def get_uptime(self) -> Dict[str, Any]:
        """Get system uptime."""
        try:
            with open("/proc/uptime") as f:
                uptime_sec = float(f.read().split()[0])

            days = int(uptime_sec // 86400)
            hours = int((uptime_sec % 86400) // 3600)
            minutes = int((uptime_sec % 3600) // 60)

            return {
                "uptime_seconds": round(uptime_sec, 0),
                "formatted": f"{days}d {hours}h {minutes}m",
                "process_uptime": round(time.time() - self._start_time, 0),
            }
        except Exception:
            return {"uptime_seconds": 0, "formatted": "unknown", "process_uptime": round(time.time() - self._start_time, 0)}

    def get_system_info(self) -> Dict[str, Any]:
        """Get comprehensive system information."""
        try:
            import platform
            info = {
                "platform": platform.platform(),
                "python_version": platform.python_version(),
                "processor": platform.processor(),
                "hostname": platform.node(),
                "cpu_count": os.cpu_count(),
                "architecture": platform.machine(),
            }
            # OS release
            try:
                with open("/etc/os-release") as f:
                    for line in f:
                        if "=" in line:
                            key, val = line.strip().split("=", 1)
                            info[f"os_{key.lower()}"] = val.strip('"')
            except Exception:
                pass

            info["uptime"] = self.get_uptime()
            info["health_overview"] = {
                comp: check.get("status", "unknown")
                for comp, check in self._checks.items()
            }
            return info
        except Exception as e:
            return {"error": str(e)}


# Global singleton
self_diagnosis = SelfDiagnosis()
