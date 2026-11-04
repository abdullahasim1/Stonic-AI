"""
SelfEvolution — Phase 8: the AI writes its own code.

Pipeline (every step is audit-logged to data/self_evolution.jsonl):
  1. DETECT — a self-diagnosis code-health alert (file + error) or a
     self_model capability gap becomes a candidate.
  2. DRAFT  — the LLM drafts a patch (anchor replacement) or a new module,
     as strict JSON: action / path / anchor / code / selftest.
  3. GUARD  — SELF_EVOLUTION_PROTECTED_PATHS is checked BEFORE anything
     else. A hit is BLOCKED and written to the audit log as a security event.
  4. STATIC GATES (host; static analysis never executes code, so this is
     safe): py_compile + pyflakes + secret-pattern grep.
  5. SANDBOX — the candidate (+ its selftest) executes ONLY inside Docker
     via services.code_pipeline.run_code_sandboxed (--network none).
     Docker unavailable  ->  refuse, no PR, ever. Fail closed.
  6. PROPOSE — on green, open a PR labeled `self-evolved` via the repo's
     GitHub integration. The PR body states the code was AI-written, lists
     the test results, and requires a human merge.

This class has NO merge capability at all: a human always merges.
Self-written code is never auto-merged — not by this loop, not by anyone.

Design rules (project standing rules):
  - Behavior is never if/else: what to fix and what code to write is decided
    by the LLM. Only SAFETY is hardcoded (this file).
  - Only one candidate is processed per run_cycle(); run_cycle() itself is
    gated to max once per 24h (timestamp file in data/).
  - SELF_EVOLUTION_ENABLED env flag (default "1") + pause()/resume() mirror
    the autonomy kill-switch pattern.
"""

import asyncio
import io
import json
import os
import re
import time
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

# ── HARD GUARDRAILS (non-negotiable; the AI may never change these) ──────────
# The AI must never be able to edit its own guardrails, the decision engine,
# the risk engine, the server entrypoint, or anything that smells like a
# credential. Modification attempts are BLOCKED + audit-logged as security
# events.
SELF_EVOLUTION_PROTECTED_PATHS = frozenset({
    "server.py",
    "services/decision_engine.py",
    "services/risk_engine.py",
    "services/self_evolution.py",  # its own guardrails — never editable by the AI
    # Safety spine (scan finding N1): the loop must never draft changes to
    # the sandbox it is tested in, the config its risk tiers live in, its
    # GitHub/PR channel, its trigger plumbing, the main agent, the
    # auto-updater that runs at every launch, or the Electron shell.
    "services/code_pipeline.py",
    "services/config.py",
    "services/github_integration.py",
    "services/trigger_bus.py",
    "services/desktop_automation.py",
    "agents/jarvis_agent.py",
    "scripts/auto_update.py",
    "electron/main.js",
})

# Directory prefixes that may never be touched at all (e.g. the test suite —
# weakening tests would quietly weaken every gate that relies on them).
_PROTECTED_PREFIXES = ("tests/",)

# Substring guard: any path containing one of these is refused.
_PROTECTED_SUBSTRINGS = (".env", "secret", "credential", ".pem", ".key")

# New modules may only be created inside these repo-relative directories.
_ALLOWED_NEW_MODULE_DIRS = ("services/", "agents/", "scripts/", "plugins/")

# Max one evolution cycle per 24h.
EVOLUTION_INTERVAL_SECONDS = 24 * 3600

_SELF_EVOLVED_LABEL = "self-evolved"

# Secret patterns: only literal-looking secret VALUES are flagged (never bare
# names like os.getenv("API_KEY"), which carry no value).
_SECRET_PATTERNS = [
    (r"sk-[A-Za-z0-9]{16,}", "openai-style key"),
    (r"AKIA[0-9A-Z]{16}", "aws access key id"),
    (r"AIza[0-9A-Za-z\-_]{35}", "google api key"),
    (r"xox[baprs]-[A-Za-z0-9\-]{10,}", "slack token"),
    (r"ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}", "github token"),
    (r"gsk_[A-Za-z0-9]{20,}", "groq api key"),
    (r"(?i)\b(api[_-]?key|secret|password|passwd|pwd|token|bearer)\b\s*[:=]\s*"
     r"['\"][A-Za-z0-9\-_/+=.]{12,}['\"]", "literal secret assignment"),
]


def _repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def _data_dir() -> Path:
    d = _repo_root() / "data"
    d.mkdir(parents=True, exist_ok=True)
    return d


def is_protected(target: str) -> bool:
    """True if the target path may never be touched by self-evolution.

    Blocks: the PROTECTED_PATHS frozenset, anything credential-like, and any
    absolute / escaping path (never let a draft reach outside the repo).
    """
    p = (target or "").strip().replace("\\", "/")
    if not p:
        return True
    if os.path.isabs(p) or p.startswith("~") or re.match(r"^[a-zA-Z]:", p):
        return True
    while p.startswith("./"):
        p = p[2:]
    parts = p.split("/")
    if ".." in parts:
        return True
    low = p.lower()
    if any(s in low for s in _PROTECTED_SUBSTRINGS):
        return True
    norm = os.path.normpath(p).replace("\\", "/")
    if norm in SELF_EVOLUTION_PROTECTED_PATHS:
        return True
    if any(norm.startswith(prefix) for prefix in _PROTECTED_PREFIXES):
        return True
    return False


def secret_scan(code: str) -> List[str]:
    """Return human-readable descriptions of secret-looking literals in code."""
    findings: List[str] = []
    for pattern, label in _SECRET_PATTERNS:
        for m in re.finditer(pattern, code or ""):
            findings.append(f"{label}: '{m.group(0)[:24]}…'")
    return findings


_DRAFT_PROMPT_TEMPLATE = """You are the code-drafting step of a self-evolution loop for the JARVIS AI codebase (Python).
A trigger was detected. Decide whether it is a legitimate small code task and, if so, draft the code.

TRIGGER
-------
{trigger}

CURRENT FILE CONTEXT (only when patching an existing file; may be truncated)
-------
{file_context}

RULES
-----
- Keep it SMALL: one focused fix or one small new module. No refactors, no new dependencies.
- New files must live under services/, agents/, scripts/ or plugins/ and end in .py.
- Never touch: server.py, services/decision_engine.py, services/risk_engine.py,
  services/self_evolution.py, services/code_pipeline.py, services/config.py,
  services/github_integration.py, services/trigger_bus.py,
  services/desktop_automation.py, agents/jarvis_agent.py,
  scripts/auto_update.py, electron/main.js, anything under tests/, or any
  .env / secret / credential / .pem / .key path.
- Code must be plain Python 3.12, stdlib only (plus imports that already exist in this repo).
- NEVER include secrets, API keys, tokens, passwords, or placeholder credentials.
- The selftest must exercise the change and FAIL LOUDLY (assert / raise / nonzero exit)
  if the change does not work. It runs in an isolated Docker container (--network none)
  appended AFTER the module code in one file, so it can only use what the code defines.
  If the change cannot be meaningfully tested in isolation, set action to "skip".

OUTPUT — strict JSON only, no markdown fences, no commentary:
{{
  "action": "patch" | "new" | "skip",
  "reason": "one sentence",
  "path": "repo-relative path, e.g. services/foo.py (omit for skip)",
  "anchor": "exact unique snippet from the file to replace (patch only, else null)",
  "code": "patch: the replacement text for anchor. new: the FULL file content.",
  "selftest": "python code appended after the module code; must fail loudly on failure"
}}
"""


class SelfEvolution:
    """Self-evolution loop: detect → draft → gates → sandbox → propose PR."""

    def __init__(self):
        self._root = _repo_root()
        self._audit_path = _data_dir() / "self_evolution.jsonl"
        self._state_path = _data_dir() / "self_evolution_state.json"
        self._state = self._load_state()
        self._stats: Dict[str, int] = {
            "cycles": 0, "candidates": 0, "blocked": 0,
            "gate_failures": 0, "sandbox_failures": 0, "prs_opened": 0,
        }

    # ── state / config ────────────────────────────────────────────────────
    def _load_state(self) -> Dict[str, Any]:
        try:
            return json.loads(self._state_path.read_text())
        except Exception:
            return {}

    def _save_state(self) -> None:
        try:
            self._state_path.write_text(json.dumps(self._state, indent=2))
        except Exception:
            pass

    @property
    def enabled(self) -> bool:
        return os.getenv("SELF_EVOLUTION_ENABLED", "1") == "1"

    @property
    def paused(self) -> bool:
        return bool(self._state.get("paused", False))

    @property
    def last_cycle_ts(self) -> float:
        return float(self._state.get("last_cycle_ts", 0) or 0)

    def pause(self) -> Dict[str, Any]:
        """Kill switch: pause self-evolution (mirrors the autonomy pattern)."""
        self._state["paused"] = True
        self._save_state()
        self._audit("system", "pause", "", False, {"note": "self-evolution paused by human"})
        return {"success": True, "self_evolution": "paused"}

    def resume(self) -> Dict[str, Any]:
        self._state["paused"] = False
        self._save_state()
        self._audit("system", "resume", "", False, {"note": "self-evolution resumed by human"})
        return {"success": True, "self_evolution": "resumed"}

    def status(self) -> Dict[str, Any]:
        return {
            "enabled": self.enabled,
            "paused": self.paused,
            "last_cycle_ts": self.last_cycle_ts,
            "interval_hours": EVOLUTION_INTERVAL_SECONDS / 3600,
            "protected_paths": sorted(SELF_EVOLUTION_PROTECTED_PATHS),
            "stats": dict(self._stats),
            "audit_log": str(self._audit_path),
        }

    def recent_audit(self, limit: int = 20) -> List[Dict[str, Any]]:
        try:
            lines = self._audit_path.read_text().strip().splitlines()
            return [json.loads(l) for l in lines[-limit:]]
        except Exception:
            return []

    # ── audit ─────────────────────────────────────────────────────────────
    def _audit(self, trigger: str, stage: str, target: str, blocked: bool,
               extra: Optional[Dict[str, Any]] = None) -> None:
        entry = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "trigger": trigger,
            "stage": stage,          # detect|guard|static|sandbox|propose|blocked|system
            "target": target,
            "blocked": blocked,
            "security_event": bool(blocked),
        }
        if extra:
            entry.update(extra)
        try:
            with self._audit_path.open("a") as f:
                f.write(json.dumps(entry) + "\n")
        except Exception as e:
            print(f"[SelfEvolution] audit write failed: {e}")

    # ── candidate detection ───────────────────────────────────────────────
    async def _collect_candidates(self) -> List[Dict[str, Any]]:
        """Code-health alerts first (concrete), then self-model capability gaps."""
        candidates: List[Dict[str, Any]] = []
        try:
            from services.self_diagnosis import self_diagnosis
            await self_diagnosis.check_code_health()
            for alert in self_diagnosis.get_alerts() or []:
                if alert.get("resolved"):
                    continue
                if alert.get("component") != "code":
                    continue
                if alert.get("severity") not in ("critical", "warning"):
                    continue
                candidates.append({
                    "kind": "diagnosis",
                    "summary": alert.get("message", ""),
                    "details": alert.get("details", {}),
                })
        except Exception as e:
            print(f"[SelfEvolution] diagnosis check failed: {e}")
        try:
            from services.self_model import self_model
            for gap in self_model.gaps() or []:
                candidates.append({
                    "kind": "capability_gap",
                    "summary": gap.get("area", ""),
                    "details": {"evidence": gap.get("evidence", ""),
                                "suggested": gap.get("suggested", "")},
                })
        except Exception as e:
            print(f"[SelfEvolution] self-model gaps failed: {e}")
        return candidates

    def _recently_proposed(self, path: str, days: int = 7) -> bool:
        """Avoid PR spam: skip a target we already proposed recently."""
        cutoff = time.time() - days * 86400
        for entry in self.recent_audit(200):
            if entry.get("stage") != "propose" or entry.get("target") != path:
                continue
            try:
                ts = datetime.fromisoformat(entry["ts"]).timestamp()
            except Exception:
                continue
            if ts >= cutoff and entry.get("pr_url"):
                return True
        return False

    # ── the cycle ─────────────────────────────────────────────────────────
    async def run_cycle(self) -> Dict[str, Any]:
        """One evolution cycle: at most ONE candidate, max once per 24h."""
        if not self.enabled:
            return {"ran": False, "reason": "SELF_EVOLUTION_ENABLED != 1"}
        if self.paused:
            return {"ran": False, "reason": "paused"}
        if time.time() - self.last_cycle_ts < EVOLUTION_INTERVAL_SECONDS:
            return {"ran": False, "reason": "cadence: <24h since last cycle"}

        self._state["last_cycle_ts"] = time.time()
        self._save_state()
        self._stats["cycles"] += 1

        candidates = await self._collect_candidates()
        if not candidates:
            self._audit("none", "detect", "", False, {"note": "no candidates"})
            return {"ran": True, "candidate": None}

        cand = candidates[0]  # at most one per cycle — the rest wait
        self._stats["candidates"] += 1
        trigger_desc = f"[{cand['kind']}] {cand['summary']} | details: {json.dumps(cand['details'])[:800]}"
        self._audit(trigger_desc, "detect", "", False, {})

        # 1) LLM drafts
        draft = await self._draft(cand)
        if not draft.get("ok"):
            self._audit(trigger_desc, "draft", "", False, {"error": draft.get("error")})
            return {"ran": True, "candidate": trigger_desc, "result": "draft_failed"}

        spec = draft["spec"]
        if spec.get("action") == "skip":
            self._audit(trigger_desc, "draft", "", False,
                        {"decision": "skip", "reason": spec.get("reason")})
            return {"ran": True, "candidate": trigger_desc, "result": "skipped"}

        path = (spec.get("path") or "").strip()

        # 2) GUARD — before anything else
        if is_protected(path):
            self._stats["blocked"] += 1
            self._audit(trigger_desc, "blocked", path, True,
                        {"reason": "protected path", "draft_reason": spec.get("reason")})
            return {"ran": True, "candidate": trigger_desc, "result": "blocked_protected_path"}

        # 3) Build the candidate file content
        built = self._build_candidate(spec)
        if not built.get("ok"):
            self._audit(trigger_desc, "draft", path, False, {"error": built.get("error")})
            return {"ran": True, "candidate": trigger_desc, "result": "build_failed"}
        final_code: str = built["code"]

        # 4) STATIC GATES (host; analysis only — never executed)
        gates = self._static_gates(final_code, path)
        if not gates["passed"]:
            self._stats["gate_failures"] += 1
            self._audit(trigger_desc, "static", path, False, {"gates": gates})
            return {"ran": True, "candidate": trigger_desc, "result": "static_gate_failed"}

        # 5) SANDBOX — Docker only, fail closed
        sandbox = await self._sandbox_test(final_code, spec.get("selftest") or "", path)
        if not sandbox.get("passed"):
            self._stats["sandbox_failures"] += 1
            self._audit(trigger_desc, "sandbox", path, False, {"sandbox": sandbox})
            return {"ran": True, "candidate": trigger_desc, "result": "sandbox_failed"}

        # 6) PROPOSE — open PR (human merges; this class cannot merge)
        if self._recently_proposed(path):
            self._audit(trigger_desc, "propose", path, False,
                        {"note": "skipped: PR already opened for this target in the last 7d"})
            return {"ran": True, "candidate": trigger_desc, "result": "duplicate_suppressed"}

        pr = await self._open_pr(trigger_desc, spec, path, final_code, gates, sandbox)
        self._audit(trigger_desc, "propose", path, False,
                    {"pr_url": pr.get("url"), "pr_number": pr.get("number"),
                     "gates": gates, "sandbox": sandbox,
                     "error": pr.get("error")})
        if pr.get("success"):
            self._stats["prs_opened"] += 1
            return {"ran": True, "candidate": trigger_desc, "result": "pr_opened",
                    "pr_url": pr.get("url")}
        return {"ran": True, "candidate": trigger_desc, "result": "pr_failed",
                "error": pr.get("error")}

    # ── drafting ──────────────────────────────────────────────────────────
    async def _draft(self, cand: Dict[str, Any]) -> Dict[str, Any]:
        trigger = f"[{cand['kind']}] {cand['summary']}\ndetails: {json.dumps(cand['details'])[:1200]}"
        file_context = "(no file context — consider a new module)"
        errors = (cand.get("details") or {}).get("errors") or []
        if errors and isinstance(errors, list):
            rel = (errors[0] or {}).get("file", "")
            if rel:
                try:
                    text = (self._root / rel).read_text()
                    file_context = f"--- {rel} (first 4000 chars) ---\n{text[:4000]}"
                except Exception:
                    file_context = f"(could not read {rel})"
        prompt = _DRAFT_PROMPT_TEMPLATE.format(trigger=trigger, file_context=file_context)
        try:
            from services.llm_gateway import llm_gateway
            raw = await llm_gateway.generate(prompt, temperature=0.3)
        except Exception as e:
            return {"ok": False, "error": f"llm gateway error: {e}"}
        if not raw:
            return {"ok": False, "error": "llm returned empty draft"}
        try:
            spec = json.loads(self._strip_fences(raw))
        except Exception as e:
            return {"ok": False, "error": f"draft not valid JSON: {e}"}
        if spec.get("action") not in ("patch", "new", "skip"):
            return {"ok": False, "error": "draft action must be patch|new|skip"}
        return {"ok": True, "spec": spec}

    @staticmethod
    def _strip_fences(text: str) -> str:
        t = text.strip()
        if t.startswith("```"):
            t = re.sub(r"^```[a-zA-Z0-9]*\n", "", t)
            t = re.sub(r"\n```\s*$", "", t)
        return t.strip()

    def _build_candidate(self, spec: Dict[str, Any]) -> Dict[str, Any]:
        action = spec.get("action")
        path = (spec.get("path") or "").strip().replace("\\", "/")
        if not path.endswith(".py"):
            return {"ok": False, "error": "path must be a .py file"}
        if is_protected(path):  # defense in depth — guard ran before, check again
            return {"ok": False, "error": "protected path"}
        if action == "new":
            if not path.startswith(_ALLOWED_NEW_MODULE_DIRS):
                return {"ok": False, "error": f"new modules only under {list(_ALLOWED_NEW_MODULE_DIRS)}"}
            if (self._root / path).exists():
                return {"ok": False, "error": "new module path already exists — use patch"}
            code = spec.get("code") or ""
            if not code.strip():
                return {"ok": False, "error": "empty code for new module"}
            return {"ok": True, "code": code}
        if action == "patch":
            anchor = spec.get("anchor") or ""
            replacement = spec.get("code") or ""
            if not anchor or not replacement:
                return {"ok": False, "error": "patch needs anchor + code"}
            fpath = self._root / path
            if not fpath.exists():
                return {"ok": False, "error": f"patch target does not exist: {path}"}
            original = fpath.read_text()
            if original.count(anchor) != 1:
                return {"ok": False,
                        "error": f"anchor must appear exactly once (found {original.count(anchor)})"}
            return {"ok": True, "code": original.replace(anchor, replacement)}
        return {"ok": False, "error": f"unknown action {action}"}

    # ── static gates (host; never executed) ───────────────────────────────
    def _static_gates(self, code: str, path: str) -> Dict[str, Any]:
        gates: Dict[str, Any] = {"passed": False}
        # 1) syntax
        try:
            compile(code, path, "exec")
            gates["py_compile"] = "pass"
        except SyntaxError as e:
            gates["py_compile"] = f"fail: {e}"
            return gates
        # 2) pyflakes
        try:
            from pyflakes.api import check as _pyflakes_check
        except ImportError:
            gates["pyflakes"] = "fail: pyflakes not installed on host"
            return gates
        buf = io.StringIO()
        with redirect_stdout(buf):
            n_errors = _pyflakes_check(code, path)
        out = buf.getvalue().strip()
        if n_errors:
            gates["pyflakes"] = f"fail: {n_errors} issue(s): {out[:600]}"
            return gates
        gates["pyflakes"] = "pass"
        # 3) secret-pattern grep
        findings = secret_scan(code)
        if findings:
            gates["secret_scan"] = f"fail: {findings[:5]}"
            return gates
        gates["secret_scan"] = "pass"
        gates["passed"] = True
        return gates

    # ── sandbox (Docker only; fail closed) ────────────────────────────────
    async def _sandbox_test(self, code: str, selftest: str, path: str) -> Dict[str, Any]:
        combined = (
            code.rstrip()
            + "\n\n# ── self-evolution selftest (sandbox only; not part of the PR) ──\n"
            + (selftest or 'raise SystemExit("no selftest provided")')
            + "\n"
        )
        try:
            from services.code_pipeline import run_code_sandboxed
            res = await asyncio.to_thread(run_code_sandboxed, combined, "python", 60)
        except Exception as e:
            return {"passed": False, "error": f"sandbox call failed: {e}"}
        if res.get("sandbox") == "unavailable":
            # Fail closed: Docker unavailable → refuse. No PR, ever.
            return {"passed": False, "refused": True,
                    "error": f"docker unavailable — refusing: {res.get('output', '')[:300]}"}
        return {
            "passed": bool(res.get("success")),
            "sandbox": res.get("sandbox"),
            "output": (res.get("output") or "")[:1500],
        }

    # ── propose PR (human merges; this class cannot merge) ────────────────
    async def _open_pr(self, trigger: str, spec: Dict[str, Any], path: str,
                       code: str, gates: Dict[str, Any],
                       sandbox: Dict[str, Any]) -> Dict[str, Any]:
        try:
            from services.github_integration import github
        except Exception as e:
            return {"success": False, "error": f"github integration unavailable: {e}"}
        if not getattr(github, "is_configured", False):
            return {"success": False, "error": "github token not configured"}
        repo = os.getenv("SELF_EVOLUTION_REPO", "abdullahasim1/Stonic-AI")
        slug = re.sub(r"[^a-z0-9]+", "-", path.lower()).strip("-")[:40]
        branch = f"self-evolved/{datetime.now(timezone.utc):%Y%m%d-%H%M%S}-{slug}"
        body = (
            "## 🤖 AI-written code — HUMAN MERGE REQUIRED\n\n"
            "This pull request was drafted by the AI's self-evolution loop (Phase 8, "
            "`services/self_evolution.py`). **Do not auto-merge: a human must review and merge.**\n\n"
            f"**Trigger:** {trigger}\n\n"
            f"**Target:** `{path}` (mode: {spec.get('action')})\n\n"
            f"**Why:** {spec.get('reason')}\n\n"
            "### Test gates\n"
            f"- py_compile: {gates.get('py_compile')}\n"
            f"- pyflakes: {gates.get('pyflakes')}\n"
            f"- secret-pattern scan: {gates.get('secret_scan')}\n"
            f"- Docker sandbox selftest (`--network none`): "
            f"{'PASS' if sandbox.get('passed') else 'FAIL'}\n"
            "```\n" + (sandbox.get("output") or "(no output)")[:1200] + "\n```\n\n"
            "### Audit\n"
            "Every step is logged on the host in `data/self_evolution.jsonl`.\n"
        )
        try:
            return await github.create_pull_request(
                repo=repo, branch=branch, file_path=path, content=code,
                title=f"[self-evolved] {spec.get('reason', path)[:70]}",
                body=body, base="main", labels=[_SELF_EVOLVED_LABEL],
            )
        except TypeError:
            # older integration without labels support — still open the PR
            res = await github.create_pull_request(
                repo=repo, branch=branch, file_path=path, content=code,
                title=f"[self-evolved] {spec.get('reason', path)[:70]}",
                body=body, base="main",
            )
            res["labels_note"] = "labels param unsupported by this integration version"
            return res
        except Exception as e:
            return {"success": False, "error": str(e)}


# Global singleton
self_evolution = SelfEvolution()
