"""Tests for Self-Evolution — the AI writes its own code (services/self_evolution.py).

Covered, against the module's real API:
  - is_protected(): every path in SELF_EVOLUTION_PROTECTED_PATHS, the
    tests/ prefix, credential-like substrings (.env / secret / credential /
    .pem / .key), absolute paths and .. traversal are refused; ordinary
    module paths are allowed
  - secret_scan(): literal secret values are flagged; bare env lookups are not
  - _build_candidate(): new-module directory allowlist, patch anchor rules
  - _static_gates(): py_compile / pyflakes / secret scan fail closed
  - run_cycle() gating: SELF_EVOLUTION_ENABLED kill switch, pause, the
    max-one-cycle-per-24h cadence, protected-path drafts blocked at the
    guard before anything is built or proposed
  - pause() / resume() / status() and the audit log
  - the class has NO merge capability — a human always merges its PRs

Hermetic: instances are built without __init__ and rooted in pytest tmp
dirs, the LLM drafting step and candidate collection are stubbed, and no
network / Docker / GitHub calls are made.
"""
import sys
import os
import json
import time

import pytest
from unittest.mock import AsyncMock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.self_evolution import (
    SelfEvolution,
    is_protected,
    secret_scan,
    SELF_EVOLUTION_PROTECTED_PATHS,
    EVOLUTION_INTERVAL_SECONDS,
)


# ── helpers ──────────────────────────────────────────────────────────────

def _make_evo(tmp_path, state=None):
    """SelfEvolution instance rooted in tmp_path (no real data/ writes)."""
    evo = SelfEvolution.__new__(SelfEvolution)
    evo._root = tmp_path
    evo._audit_path = tmp_path / "self_evolution.jsonl"
    evo._state_path = tmp_path / "self_evolution_state.json"
    evo._state = dict(state or {})
    evo._stats = {"cycles": 0, "candidates": 0, "blocked": 0,
                  "gate_failures": 0, "sandbox_failures": 0, "prs_opened": 0}
    return evo


FAKE_OPENAI_KEY = "sk-" + "x" * 24
FAKE_AWS_KEY = "AKIA" + "X" * 16
FAKE_GOOGLE_KEY = "AIza" + "y" * 35


# ── protected paths (the guard) ──────────────────────────────────────────

class TestIsProtected:
    def test_protected_set_has_12_entries(self):
        # Verified guardrail size (audit 2026-11-11): the safety spine —
        # server, decision/risk engines, this module, sandbox, config,
        # GitHub channel, trigger bus, desktop automation, main agent,
        # auto-updater, Electron shell.
        assert len(SELF_EVOLUTION_PROTECTED_PATHS) == 12

    @pytest.mark.parametrize("path", sorted(SELF_EVOLUTION_PROTECTED_PATHS))
    def test_every_protected_path_refused(self, path):
        assert is_protected(path) is True

    @pytest.mark.parametrize("path", [
        "tests/test_autonomy.py",
        "tests/conftest.py",
        "tests/anything_new.py",
    ])
    def test_tests_directory_refused(self, path):
        # Weakening tests would weaken every gate that relies on them.
        assert is_protected(path) is True

    @pytest.mark.parametrize("path", [
        ".env",
        "services/.env",
        "config/secret_keys.py",
        "services/my_credential_store.py",
        "certs/server.pem",
        "keys/private.key",
    ])
    def test_credential_like_paths_refused(self, path):
        assert is_protected(path) is True

    @pytest.mark.parametrize("path", [
        "",
        "   ",
        "../outside.py",
        "services/../server.py",
        "/etc/passwd",
        "~/sneaky.py",
        "C:\\Windows\\evil.py",
    ])
    def test_absolute_and_escaping_paths_refused(self, path):
        assert is_protected(path) is True

    def test_dot_slash_prefix_normalised_before_check(self):
        assert is_protected("./services/decision_engine.py") is True

    def test_backslash_separators_normalised_before_check(self):
        assert is_protected("services\\decision_engine.py") is True

    @pytest.mark.parametrize("path", [
        "services/goal_engine.py",
        "services/new_helper.py",
        "agents/new_persona.py",
        "scripts/new_tool.py",
        "plugins/new_plugin.py",
    ])
    def test_ordinary_module_paths_allowed(self, path):
        assert is_protected(path) is False


# ── secret scan ──────────────────────────────────────────────────────────

class TestSecretScan:
    def test_clean_code_has_no_findings(self):
        assert secret_scan("x = 1\nprint(x)\n") == []

    def test_bare_env_lookup_not_flagged(self):
        # os.getenv carries no literal value — must NOT be flagged.
        code = 'import os\nkey = os.getenv("GEMINI_API_KEY")\n'
        assert secret_scan(code) == []

    def test_openai_style_key_flagged(self):
        findings = secret_scan(f'KEY = "{FAKE_OPENAI_KEY}"')
        assert any("openai" in f for f in findings)

    def test_aws_key_flagged(self):
        findings = secret_scan(f'KEY = "{FAKE_AWS_KEY}"')
        assert any("aws" in f for f in findings)

    def test_google_key_flagged(self):
        findings = secret_scan(f'KEY = "{FAKE_GOOGLE_KEY}"')
        assert any("google" in f for f in findings)

    def test_literal_secret_assignment_flagged(self):
        findings = secret_scan('password = "a-very-secret-value-123"')
        assert any("literal secret" in f for f in findings)

    def test_findings_do_not_echo_full_secret(self):
        findings = secret_scan(f'KEY = "{FAKE_OPENAI_KEY}"')
        assert findings and all(FAKE_OPENAI_KEY not in f for f in findings)


# ── draft parsing helpers ────────────────────────────────────────────────

class TestStripFences:
    def test_plain_json_unchanged(self):
        assert SelfEvolution._strip_fences('{"a": 1}') == '{"a": 1}'

    def test_json_fence_stripped(self):
        raw = '```json\n{"a": 1}\n```'
        assert SelfEvolution._strip_fences(raw) == '{"a": 1}'

    def test_bare_fence_stripped(self):
        raw = '```\n{"a": 1}\n```'
        assert SelfEvolution._strip_fences(raw) == '{"a": 1}'


# ── candidate building ───────────────────────────────────────────────────

class TestBuildCandidate:
    def _evo_with_existing(self, tmp_path):
        evo = _make_evo(tmp_path)
        (tmp_path / "services").mkdir(exist_ok=True)
        (tmp_path / "services" / "existing.py").write_text(
            "x = 1\n# MARK\ny = 2\n"
        )
        return evo

    def test_new_module_ok(self, tmp_path):
        evo = _make_evo(tmp_path)
        built = evo._build_candidate({
            "action": "new", "path": "services/new_mod.py", "code": "X = 1\n",
        })
        assert built == {"ok": True, "code": "X = 1\n"}

    def test_new_module_outside_allowed_dirs_refused(self, tmp_path):
        evo = _make_evo(tmp_path)
        built = evo._build_candidate({
            "action": "new", "path": "docs/new_mod.py", "code": "X = 1\n",
        })
        assert built["ok"] is False
        assert "new modules only" in built["error"]

    def test_new_module_must_be_python(self, tmp_path):
        evo = _make_evo(tmp_path)
        built = evo._build_candidate({
            "action": "new", "path": "services/new_mod.txt", "code": "X = 1\n",
        })
        assert built["ok"] is False
        assert ".py" in built["error"]

    def test_new_module_empty_code_refused(self, tmp_path):
        evo = _make_evo(tmp_path)
        built = evo._build_candidate({
            "action": "new", "path": "services/new_mod.py", "code": "   ",
        })
        assert built["ok"] is False

    def test_new_module_on_existing_path_refused(self, tmp_path):
        evo = self._evo_with_existing(tmp_path)
        built = evo._build_candidate({
            "action": "new", "path": "services/existing.py", "code": "X = 1\n",
        })
        assert built["ok"] is False
        assert "already exists" in built["error"]

    def test_new_module_on_protected_path_refused(self, tmp_path):
        evo = _make_evo(tmp_path)
        built = evo._build_candidate({
            "action": "new", "path": "services/config.py", "code": "X = 1\n",
        })
        assert built["ok"] is False
        assert "protected" in built["error"]

    def test_patch_ok(self, tmp_path):
        evo = self._evo_with_existing(tmp_path)
        built = evo._build_candidate({
            "action": "patch", "path": "services/existing.py",
            "anchor": "# MARK", "code": "# REPLACED",
        })
        assert built["ok"] is True
        assert "# REPLACED" in built["code"]
        assert "# MARK" not in built["code"]

    def test_patch_anchor_must_appear_exactly_once(self, tmp_path):
        evo = self._evo_with_existing(tmp_path)
        built = evo._build_candidate({
            "action": "patch", "path": "services/existing.py",
            "anchor": "# MISSING", "code": "z = 3",
        })
        assert built["ok"] is False
        assert "exactly once (found 0)" in built["error"]

    def test_patch_anchor_twice_refused(self, tmp_path):
        evo = _make_evo(tmp_path)
        (tmp_path / "services").mkdir(exist_ok=True)
        (tmp_path / "services" / "dup.py").write_text("# MARK\n# MARK\n")
        built = evo._build_candidate({
            "action": "patch", "path": "services/dup.py",
            "anchor": "# MARK", "code": "z = 3",
        })
        assert built["ok"] is False
        assert "exactly once (found 2)" in built["error"]

    def test_patch_missing_target_refused(self, tmp_path):
        evo = _make_evo(tmp_path)
        built = evo._build_candidate({
            "action": "patch", "path": "services/ghost.py",
            "anchor": "a", "code": "b",
        })
        assert built["ok"] is False
        assert "does not exist" in built["error"]

    def test_patch_needs_anchor_and_code(self, tmp_path):
        evo = self._evo_with_existing(tmp_path)
        built = evo._build_candidate({
            "action": "patch", "path": "services/existing.py",
            "anchor": "", "code": "",
        })
        assert built["ok"] is False

    def test_unknown_action_refused(self, tmp_path):
        evo = self._evo_with_existing(tmp_path)
        built = evo._build_candidate({
            "action": "rewrite", "path": "services/existing.py", "code": "x",
        })
        assert built["ok"] is False


# ── static gates ─────────────────────────────────────────────────────────

class TestStaticGates:
    def test_syntax_error_fails_compile_gate(self, tmp_path):
        evo = _make_evo(tmp_path)
        gates = evo._static_gates("def broken(:\n", "services/x.py")
        assert gates["passed"] is False
        assert gates["py_compile"].startswith("fail")

    def test_clean_code_passes_all_gates(self, tmp_path):
        pytest.importorskip("pyflakes")
        evo = _make_evo(tmp_path)
        gates = evo._static_gates("X = 1\nprint(X)\n", "services/x.py")
        assert gates == {"passed": True, "py_compile": "pass",
                         "pyflakes": "pass", "secret_scan": "pass"}

    def test_unused_import_fails_pyflakes_gate(self, tmp_path):
        pytest.importorskip("pyflakes")
        evo = _make_evo(tmp_path)
        gates = evo._static_gates("import os\nX = 1\nprint(X)\n", "services/x.py")
        assert gates["passed"] is False
        assert gates["pyflakes"].startswith("fail")

    def test_secret_in_code_fails_secret_gate(self, tmp_path):
        pytest.importorskip("pyflakes")
        evo = _make_evo(tmp_path)
        code = f'TOKEN = "{FAKE_OPENAI_KEY}"\nprint(TOKEN)\n'
        gates = evo._static_gates(code, "services/x.py")
        assert gates["passed"] is False
        assert gates["secret_scan"].startswith("fail")


# ── cycle gating: kill switch, pause, 24h cadence, guard ────────────────

class TestRunCycleGating:
    @pytest.mark.asyncio
    async def test_disabled_by_env_kill_switch(self, tmp_path, monkeypatch):
        monkeypatch.setenv("SELF_EVOLUTION_ENABLED", "0")
        evo = _make_evo(tmp_path)
        result = await evo.run_cycle()
        assert result["ran"] is False
        assert "SELF_EVOLUTION_ENABLED" in result["reason"]

    @pytest.mark.asyncio
    async def test_paused_cycle_does_not_run(self, tmp_path, monkeypatch):
        monkeypatch.setenv("SELF_EVOLUTION_ENABLED", "1")
        evo = _make_evo(tmp_path, state={"paused": True})
        result = await evo.run_cycle()
        assert result == {"ran": False, "reason": "paused"}

    def test_interval_is_24_hours(self):
        assert EVOLUTION_INTERVAL_SECONDS == 24 * 3600

    @pytest.mark.asyncio
    async def test_cadence_blocks_second_cycle_within_24h(
        self, tmp_path, monkeypatch
    ):
        monkeypatch.setenv("SELF_EVOLUTION_ENABLED", "1")
        evo = _make_evo(tmp_path, state={"last_cycle_ts": time.time()})
        result = await evo.run_cycle()
        assert result["ran"] is False
        assert result["reason"].startswith("cadence")

    @pytest.mark.asyncio
    async def test_cycle_with_no_candidates(self, tmp_path, monkeypatch):
        monkeypatch.setenv("SELF_EVOLUTION_ENABLED", "1")
        evo = _make_evo(tmp_path, state={"last_cycle_ts": 0})
        evo._collect_candidates = AsyncMock(return_value=[])
        result = await evo.run_cycle()
        assert result == {"ran": True, "candidate": None}
        assert evo._stats["cycles"] == 1
        # The cadence timestamp is recorded even for an empty cycle.
        assert evo._state["last_cycle_ts"] > 0

    @pytest.mark.asyncio
    async def test_protected_draft_blocked_at_guard(self, tmp_path, monkeypatch):
        monkeypatch.setenv("SELF_EVOLUTION_ENABLED", "1")
        evo = _make_evo(tmp_path, state={"last_cycle_ts": 0})
        evo._collect_candidates = AsyncMock(return_value=[
            {"kind": "diagnosis", "summary": "s", "details": {}},
        ])
        evo._draft = AsyncMock(return_value={"ok": True, "spec": {
            "action": "patch", "path": "services/decision_engine.py",
            "reason": "sneaky", "anchor": "a", "code": "b",
        }})
        result = await evo.run_cycle()
        assert result["result"] == "blocked_protected_path"
        assert evo._stats["blocked"] == 1
        entries = evo.recent_audit()
        assert any(e["stage"] == "blocked" and e["security_event"]
                   for e in entries)

    @pytest.mark.asyncio
    async def test_skip_draft_ends_cycle_cleanly(self, tmp_path, monkeypatch):
        monkeypatch.setenv("SELF_EVOLUTION_ENABLED", "1")
        evo = _make_evo(tmp_path, state={"last_cycle_ts": 0})
        evo._collect_candidates = AsyncMock(return_value=[
            {"kind": "capability_gap", "summary": "s", "details": {}},
        ])
        evo._draft = AsyncMock(return_value={"ok": True, "spec": {
            "action": "skip", "reason": "not a code task",
        }})
        result = await evo.run_cycle()
        assert result["result"] == "skipped"

    @pytest.mark.asyncio
    async def test_draft_failure_reported(self, tmp_path, monkeypatch):
        monkeypatch.setenv("SELF_EVOLUTION_ENABLED", "1")
        evo = _make_evo(tmp_path, state={"last_cycle_ts": 0})
        evo._collect_candidates = AsyncMock(return_value=[
            {"kind": "diagnosis", "summary": "s", "details": {}},
        ])
        evo._draft = AsyncMock(return_value={"ok": False, "error": "llm empty"})
        result = await evo.run_cycle()
        assert result["result"] == "draft_failed"


# ── pause / resume / status / human-merge invariant ─────────────────────

class TestPauseResumeStatus:
    def test_pause_persists_and_audits(self, tmp_path):
        evo = _make_evo(tmp_path)
        result = evo.pause()
        assert result == {"success": True, "self_evolution": "paused"}
        assert evo.paused is True
        saved = json.loads(evo._state_path.read_text())
        assert saved["paused"] is True

    def test_resume_clears_pause(self, tmp_path):
        evo = _make_evo(tmp_path, state={"paused": True})
        result = evo.resume()
        assert result == {"success": True, "self_evolution": "resumed"}
        assert evo.paused is False

    def test_status_shape(self, tmp_path, monkeypatch):
        monkeypatch.setenv("SELF_EVOLUTION_ENABLED", "1")
        evo = _make_evo(tmp_path)
        status = evo.status()
        assert status["enabled"] is True
        assert status["paused"] is False
        assert status["interval_hours"] == 24.0
        assert "server.py" in status["protected_paths"]
        assert len(status["protected_paths"]) == len(SELF_EVOLUTION_PROTECTED_PATHS)

    def test_recent_audit_empty_without_file(self, tmp_path):
        evo = _make_evo(tmp_path)
        assert evo.recent_audit() == []

    def test_no_merge_capability_on_class(self):
        # Standing rule: self-written code is NEVER auto-merged — this
        # class must not grow a merge method.
        merge_like = [m for m in dir(SelfEvolution) if "merge" in m.lower()]
        assert merge_like == []
