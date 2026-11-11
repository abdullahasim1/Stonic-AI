"""Tests for the Decision Engine — autonomous choice (services/decision_engine.py).

Covered, against the engine's real public API:
  - verdict parsing (_parse_verdict): JSON tolerance, decision normalisation,
    urgency clamping, plan dropped for "nothing"
  - config / kill switch: AUTONOMY_ENABLED force-disable, persisted pause
    surviving restarts, AUTONOMY_MAX_ACTIONS_PER_HOUR parsing
  - pause() / resume() / status()
  - decide_and_act flow: paused short-circuit, "nothing" outcome, "act"
    outcome, hourly action budget (throttle), LLM failure -> restraint
  - safety gating through the real risk engine (services/risk_engine.py):
    money tools are BLOCKED in every risk level (including fearless),
    cautious tools (send/write/delete/unlock) need confirmation at the
    default balanced level, safe read-only tools are allowed, unknown
    tools default to cautious
  - autonomous execution never self-approves: the confirm callback the
    engine hands to the orchestrator always defers to a human

Hermetic: no network, no real LLM calls (the LLM callable is stubbed),
all persisted state / audit writes are redirected to pytest tmp dirs.
"""
import sys
import os
import json
import time
import types

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import services.decision_engine as de_module
from services.decision_engine import DecisionEngine


# ── helpers ──────────────────────────────────────────────────────────────

def _make_engine(monkeypatch, tmp_path, env=None, paused_state=None):
    """DecisionEngine with state + audit redirected into tmp_path."""
    state_path = tmp_path / "autonomy_state.json"
    if paused_state is not None:
        state_path.write_text(json.dumps(paused_state))
    monkeypatch.setattr(de_module, "DATA_DIR", tmp_path)
    monkeypatch.setattr(de_module, "STATE_PATH", state_path)
    monkeypatch.setattr(de_module, "AUDIT_PATH", tmp_path / "autonomy_audit.jsonl")
    monkeypatch.delenv("AUTONOMY_ENABLED", raising=False)
    monkeypatch.delenv("AUTONOMY_MAX_ACTIONS_PER_HOUR", raising=False)
    for key, value in (env or {}).items():
        monkeypatch.setenv(key, value)
    return DecisionEngine()


def _wire_verdict(engine, verdict):
    """Stub context-building + the LLM decision; keep the flow hermetic."""
    engine._build_context = AsyncMock(return_value="test context")
    engine._ask_decision = AsyncMock(return_value=verdict)
    engine._record_episode = MagicMock(return_value=42)


# ── verdict parsing ──────────────────────────────────────────────────────

class TestParseVerdict:
    def test_valid_act_verdict(self):
        v = DecisionEngine._parse_verdict(
            '{"decision": "act", "reasoning": "goal needs it", '
            '"plan": "check the goal file", "urgency": 0.7}'
        )
        assert v["decision"] == "act"
        assert v["reasoning"] == "goal needs it"
        assert v["plan"] == "check the goal file"
        assert v["urgency"] == pytest.approx(0.7)

    def test_nothing_drops_plan(self):
        v = DecisionEngine._parse_verdict(
            '{"decision": "nothing", "reasoning": "quiet", "plan": "do stuff"}'
        )
        assert v["decision"] == "nothing"
        assert v["plan"] == ""

    def test_unknown_decision_becomes_nothing(self):
        v = DecisionEngine._parse_verdict('{"decision": "maybe", "plan": "x"}')
        assert v["decision"] == "nothing"
        assert v["plan"] == ""

    def test_decision_is_case_insensitive(self):
        v = DecisionEngine._parse_verdict('{"decision": " ACT ", "plan": "p"}')
        assert v["decision"] == "act"

    def test_code_fences_and_prose_tolerated(self):
        raw = 'Here is my verdict:\n```json\n{"decision": "act", "plan": "p"}\n```\n'
        v = DecisionEngine._parse_verdict(raw)
        assert v["decision"] == "act"
        assert v["plan"] == "p"

    @pytest.mark.parametrize("raw", [None, "", "not json at all", "{broken", "[]"])
    def test_unparseable_falls_back_to_nothing(self, raw):
        v = DecisionEngine._parse_verdict(raw)
        assert v["decision"] == "nothing"
        assert v["plan"] == ""
        assert v["urgency"] == 0.0

    @pytest.mark.parametrize("given,expected", [(1.7, 1.0), (-0.4, 0.0), (0.25, 0.25)])
    def test_urgency_clamped_to_unit_interval(self, given, expected):
        v = DecisionEngine._parse_verdict(
            json.dumps({"decision": "nothing", "urgency": given})
        )
        assert v["urgency"] == pytest.approx(expected)

    def test_non_numeric_urgency_becomes_zero(self):
        v = DecisionEngine._parse_verdict(
            '{"decision": "nothing", "urgency": "high"}'
        )
        assert v["urgency"] == 0.0

    def test_plan_truncated_at_800_chars(self):
        v = DecisionEngine._parse_verdict(
            json.dumps({"decision": "act", "plan": "x" * 1200})
        )
        assert len(v["plan"]) == 800


# ── config / kill switch ─────────────────────────────────────────────────

class TestEngineConfig:
    def test_defaults_enabled_budget_20(self, monkeypatch, tmp_path):
        eng = _make_engine(monkeypatch, tmp_path)
        assert eng.enabled is True
        assert eng.max_actions_per_hour == 20

    def test_env_force_disable(self, monkeypatch, tmp_path):
        eng = _make_engine(monkeypatch, tmp_path, env={"AUTONOMY_ENABLED": "0"})
        assert eng.enabled is False

    def test_env_budget_override(self, monkeypatch, tmp_path):
        eng = _make_engine(
            monkeypatch, tmp_path, env={"AUTONOMY_MAX_ACTIONS_PER_HOUR": "5"}
        )
        assert eng.max_actions_per_hour == 5

    def test_invalid_budget_falls_back_to_default(self, monkeypatch, tmp_path):
        eng = _make_engine(
            monkeypatch, tmp_path, env={"AUTONOMY_MAX_ACTIONS_PER_HOUR": "abc"}
        )
        assert eng.max_actions_per_hour == 20

    def test_persisted_pause_honoured_on_boot(self, monkeypatch, tmp_path):
        eng = _make_engine(monkeypatch, tmp_path, paused_state={"paused": True})
        assert eng.enabled is False

    def test_corrupt_state_file_means_not_paused(self, monkeypatch, tmp_path):
        (tmp_path / "autonomy_state.json").write_text("{corrupt")
        eng = _make_engine(monkeypatch, tmp_path)
        assert eng.enabled is True


# ── pause / resume / status ──────────────────────────────────────────────

class TestPauseResume:
    def test_pause_disables_and_persists(self, monkeypatch, tmp_path):
        eng = _make_engine(monkeypatch, tmp_path)
        result = eng.pause()
        assert result == {"success": True, "autonomy": "paused"}
        assert eng.enabled is False
        saved = json.loads((tmp_path / "autonomy_state.json").read_text())
        assert saved["paused"] is True

    def test_pause_survives_restart(self, monkeypatch, tmp_path):
        eng = _make_engine(monkeypatch, tmp_path)
        eng.pause()
        restarted = _make_engine(monkeypatch, tmp_path)
        assert restarted.enabled is False

    def test_resume_reenables_and_clears_state(self, monkeypatch, tmp_path):
        eng = _make_engine(monkeypatch, tmp_path, paused_state={"paused": True})
        result = eng.resume()
        assert result == {"success": True, "autonomy": "resumed"}
        assert eng.enabled is True
        saved = json.loads((tmp_path / "autonomy_state.json").read_text())
        assert saved["paused"] is False

    def test_resume_honours_env_force_disable(self, monkeypatch, tmp_path):
        eng = _make_engine(
            monkeypatch, tmp_path,
            env={"AUTONOMY_ENABLED": "0"}, paused_state={"paused": True},
        )
        eng.resume()
        # AUTONOMY_ENABLED != "1" is a hard force-disable: resume cannot
        # override the human's env kill switch.
        assert eng.enabled is False

    def test_status_shape(self, monkeypatch, tmp_path):
        eng = _make_engine(monkeypatch, tmp_path)
        status = eng.status()
        assert status["enabled"] is True
        assert status["started"] is False
        assert status["max_actions_per_hour"] == 20
        assert status["actions_this_hour"] == 0
        assert status["stats"]["events_seen"] == 0

    def test_recent_audit_empty_without_file(self, monkeypatch, tmp_path):
        eng = _make_engine(monkeypatch, tmp_path)
        assert eng.recent_audit() == []


# ── the decision flow ────────────────────────────────────────────────────

class TestDecideAndAct:
    @pytest.mark.asyncio
    async def test_paused_engine_ignores_trigger(self, monkeypatch, tmp_path):
        eng = _make_engine(monkeypatch, tmp_path)
        eng.enabled = False
        eng._ask_decision = AsyncMock(side_effect=AssertionError("must not think"))
        result = await eng.decide_and_act({"type": "tick", "source": "chrono"})
        assert result == {"decision": "paused"}
        assert eng.status()["stats"]["events_seen"] == 1

    @pytest.mark.asyncio
    async def test_nothing_verdict_takes_no_action(self, monkeypatch, tmp_path):
        eng = _make_engine(monkeypatch, tmp_path)
        _wire_verdict(eng, {"decision": "nothing", "reasoning": "all quiet",
                            "plan": "", "urgency": 0.1})
        eng._execute_plan = AsyncMock(side_effect=AssertionError("must not execute"))
        result = await eng.decide_and_act({"type": "tick"})
        assert result["decision"] == "nothing"
        assert result["reasoning"] == "all quiet"
        assert eng.status()["stats"]["decided_nothing"] == 1

    @pytest.mark.asyncio
    async def test_act_verdict_executes_plan(self, monkeypatch, tmp_path):
        eng = _make_engine(monkeypatch, tmp_path)
        _wire_verdict(eng, {"decision": "act", "reasoning": "goal due",
                            "plan": "check the file", "urgency": 0.8})
        eng._execute_plan = AsyncMock(return_value={
            "success": True, "actions": [], "deferred": [],
            "outcome": "done", "episode_id": 42,
        })
        result = await eng.decide_and_act({"type": "file_new"})
        assert result["decision"] == "act"
        assert result["outcome"] == "done"
        stats = eng.status()["stats"]
        assert stats["decided_act"] == 1
        assert stats["actions_ok"] == 1

    @pytest.mark.asyncio
    async def test_act_with_empty_plan_is_nothing(self, monkeypatch, tmp_path):
        eng = _make_engine(monkeypatch, tmp_path)
        _wire_verdict(eng, {"decision": "act", "reasoning": "vague",
                            "plan": "   ", "urgency": 0.5})
        eng._execute_plan = AsyncMock(side_effect=AssertionError("must not execute"))
        result = await eng.decide_and_act({"type": "tick"})
        assert result["decision"] == "nothing"

    @pytest.mark.asyncio
    async def test_hourly_budget_throttles_actions(self, monkeypatch, tmp_path):
        eng = _make_engine(monkeypatch, tmp_path)
        eng.max_actions_per_hour = 2
        now = time.time()
        eng._action_times = [now, now]
        _wire_verdict(eng, {"decision": "act", "reasoning": "act",
                            "plan": "do it", "urgency": 0.5})
        eng._execute_plan = AsyncMock(side_effect=AssertionError("must not execute"))
        result = await eng.decide_and_act({"type": "tick"})
        assert result["decision"] == "nothing"
        assert "budget" in result["reasoning"].lower()
        assert eng.status()["stats"]["throttled"] == 1

    @pytest.mark.asyncio
    async def test_old_actions_expire_from_budget_window(self, monkeypatch, tmp_path):
        eng = _make_engine(monkeypatch, tmp_path)
        eng.max_actions_per_hour = 1
        eng._action_times = [time.time() - 3700]  # older than the 1h window
        _wire_verdict(eng, {"decision": "act", "reasoning": "act",
                            "plan": "do it", "urgency": 0.5})
        eng._execute_plan = AsyncMock(return_value={
            "success": True, "actions": [], "deferred": [],
            "outcome": "done", "episode_id": 42,
        })
        result = await eng.decide_and_act({"type": "tick"})
        assert result["decision"] == "act"

    @pytest.mark.asyncio
    async def test_failed_execution_counted(self, monkeypatch, tmp_path):
        eng = _make_engine(monkeypatch, tmp_path)
        _wire_verdict(eng, {"decision": "act", "reasoning": "act",
                            "plan": "do it", "urgency": 0.5})
        eng._execute_plan = AsyncMock(return_value={
            "success": False, "actions": [], "deferred": [],
            "outcome": "boom", "episode_id": 42,
        })
        await eng.decide_and_act({"type": "tick"})
        assert eng.status()["stats"]["actions_failed"] == 1

    @pytest.mark.asyncio
    async def test_engine_error_never_raises(self, monkeypatch, tmp_path):
        eng = _make_engine(monkeypatch, tmp_path)
        eng._build_context = AsyncMock(side_effect=RuntimeError("context boom"))
        result = await eng.decide_and_act({"type": "tick"})
        assert result["decision"] == "error"
        assert "context boom" in result["reason"]

    @pytest.mark.asyncio
    async def test_audit_written_to_redirected_path(self, monkeypatch, tmp_path):
        eng = _make_engine(monkeypatch, tmp_path)
        eng.enabled = False
        await eng.decide_and_act({"type": "tick", "source": "chrono",
                                  "summary": "quiet tick"})
        lines = (tmp_path / "autonomy_audit.jsonl").read_text().strip().splitlines()
        assert len(lines) == 1
        entry = json.loads(lines[0])
        assert entry["decision"] == "paused"
        assert entry["event_type"] == "tick"


class TestAskDecision:
    @pytest.mark.asyncio
    async def test_llm_json_verdict_used(self, monkeypatch, tmp_path):
        eng = _make_engine(monkeypatch, tmp_path)
        eng._llm_call = AsyncMock(return_value=(
            '{"decision": "act", "reasoning": "r", "plan": "p", "urgency": 0.5}'
        ))
        verdict = await eng._ask_decision({"type": "tick"}, "ctx")
        assert verdict["decision"] == "act"
        assert verdict["plan"] == "p"

    @pytest.mark.asyncio
    async def test_llm_failure_chooses_restraint(self, monkeypatch, tmp_path):
        eng = _make_engine(monkeypatch, tmp_path)
        eng._llm_call = AsyncMock(side_effect=RuntimeError("llm down"))
        verdict = await eng._ask_decision({"type": "tick"}, "ctx")
        assert verdict["decision"] == "nothing"
        assert verdict["plan"] == ""


# ── safety gating via the real risk engine ───────────────────────────────

def _make_risk_engine(level="balanced"):
    """RiskTierEngine without touching data/risk_level.json on disk."""
    from services.risk_engine import RiskTierEngine
    eng = RiskTierEngine.__new__(RiskTierEngine)
    eng._pending = {}
    eng._pending_ttl = 120
    eng._risk_level = level
    return eng


class TestRiskGateForAutonomy:
    @pytest.mark.parametrize("tool", [
        "transfer_money", "send_money", "spend_money", "make_payment",
        "place_order", "buy_crypto", "withdraw_funds", "pay_invoice",
    ])
    def test_money_tools_hard_blocked(self, tool):
        eng = _make_risk_engine("balanced")
        assert eng.gate(tool, {}) == "block"

    @pytest.mark.parametrize("tool", [
        "transfer_money", "make_payment", "buy_crypto", "shutdown",
    ])
    def test_blocked_even_in_fearless(self, tool):
        # Fearless can auto-run cautious tools — never blocked ones.
        # Money movement stays blocked in EVERY mode (config Phase-3 rule).
        eng = _make_risk_engine("fearless")
        assert eng.gate(tool, {}) == "block"

    def test_money_pattern_in_args_blocked(self):
        eng = _make_risk_engine("balanced")
        assert eng.gate("run_generic", {"note": "transfer_money now"}) == "block"

    @pytest.mark.parametrize("tool", [
        "send_email", "send_whatsapp", "write_file", "delete_file",
        "delete_folder", "unlock_phone", "kill_process", "run_shell_command",
    ])
    def test_cautious_tools_need_confirmation_when_balanced(self, tool):
        eng = _make_risk_engine("balanced")
        assert eng.gate(tool, {}) == "confirm"

    @pytest.mark.parametrize("tool", ["get_system_info", "list_files",
                                      "read_file", "search_web", "status"])
    def test_safe_readonly_tools_allowed(self, tool):
        eng = _make_risk_engine("balanced")
        assert eng.gate(tool, {}) == "allow"

    def test_unknown_tool_defaults_to_cautious(self):
        from services.risk_engine import RiskTier
        eng = _make_risk_engine("balanced")
        assert eng.classify("some_unknown_tool_xyz", {}) == RiskTier.CAUTIOUS
        assert eng.gate("some_unknown_tool_xyz", {}) == "confirm"

    def test_fearless_auto_confirms_cautious_only(self):
        eng = _make_risk_engine("fearless")
        assert eng.gate("send_email", {}) == "allow"

    def test_invalid_risk_level_rejected(self, monkeypatch):
        eng = _make_risk_engine("balanced")
        monkeypatch.setattr(eng, "_save_risk_level", lambda: None)
        result = eng.set_risk_level("reckless")
        assert result["success"] is False
        assert eng._risk_level == "balanced"

    def test_setting_fearless_clears_pending(self, monkeypatch):
        eng = _make_risk_engine("balanced")
        eng._pending = {"abc": {"id": "abc", "tool": "x", "args": {},
                                "question": "?", "created_at": time.time()}}
        monkeypatch.setattr(eng, "_save_risk_level", lambda: None)
        result = eng.set_risk_level("fearless")
        assert result["success"] is True
        assert eng._pending == {}


# ── autonomous execution never self-approves ─────────────────────────────

class TestAutonomousConfirmDefers:
    @pytest.mark.asyncio
    async def test_confirm_callback_defers_and_records_pending(
        self, monkeypatch, tmp_path
    ):
        eng = _make_engine(monkeypatch, tmp_path)

        captured = {}

        async def fake_run(**kwargs):
            captured.update(kwargs)
            return {"success": True, "actions": [], "reply": "ok"}

        fake_orchestrator = MagicMock()
        fake_orchestrator.run = fake_run
        orch_mod = types.ModuleType("services.agent_orchestrator")
        orch_mod.agent_orchestrator = fake_orchestrator

        fake_risk = MagicMock()
        fake_risk.gate = lambda tool, args=None: "confirm"
        risk_mod = types.ModuleType("services.risk_engine")
        risk_mod.risk_engine = fake_risk

        learn_mod = types.ModuleType("services.learning_engine")
        learn_mod.learning_engine = MagicMock()

        with patch.dict(sys.modules, {
            "services.agent_orchestrator": orch_mod,
            "services.risk_engine": risk_mod,
            "services.learning_engine": learn_mod,
        }):
            result = await eng._execute_plan(
                {"type": "tick", "source": "test", "summary": "s"},
                "send the email", 0.5,
            )

        assert result["success"] is True
        # The orchestrator received the real risk gate as its check.
        assert captured["risk_check"] is fake_risk.gate

        # A tool needing confirmation in autonomous mode: the engine's own
        # confirm callback must refuse execution and record it as pending
        # for the human — never approve on the human's behalf.
        confirm = captured["confirm_callback"]
        approved = await confirm("send_email", {"to": "someone"}, "Send?")
        assert approved is False
        fake_risk.create_pending.assert_called_once_with(
            "send_email", {"to": "someone"}
        )
        assert eng.status()["stats"]["deferred_confirmations"] == 1
