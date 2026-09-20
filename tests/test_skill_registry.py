"""Tests for Skill Registry — Living, Expandable Capability System."""
import sys
import os
import pytest
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.skill_registry import SkillRegistry
from agents.memory_db import MemoryDB


class TestSkillRegistry:
    """Test skill registry functionality."""

    @pytest.fixture
    def registry(self, tmp_path):
        """Create a fresh SkillRegistry with temp DB."""
        db_path = str(tmp_path / "test_memory.db")
        test_memory_db = MemoryDB(db_path)
        
        # Patch the skill registry to use our test database
        original_get_conn = SkillRegistry._get_conn
        SkillRegistry._get_conn = lambda self: test_memory_db._get_conn()
        
        reg = SkillRegistry()
        yield reg
        
        # Restore original method
        SkillRegistry._get_conn = original_get_conn
        if os.path.exists(db_path):
            os.remove(db_path)

    def test_register_skill(self, registry):
        """Should register a new skill."""
        result = registry.register_skill("test_skill", "Test description", "test")
        assert result is True

    def test_get_skill(self, registry):
        """Should retrieve a registered skill."""
        registry.register_skill("my_skill", "My description", "test")
        skill = registry.get_skill("my_skill")
        assert skill is not None
        assert skill["name"] == "my_skill"
        assert skill["description"] == "My description"

    def test_get_all_skills(self, registry):
        """Should return all skills."""
        registry.register_skill("skill_a", "A", "test")
        registry.register_skill("skill_b", "B", "test")
        skills = registry.get_all_skills()
        assert len(skills) >= 2

    def test_auto_register(self, registry):
        """Should auto-register from tool execution."""
        registry.auto_register_from_execution("open_app", "open firefox", True, 150.0)
        skill = registry.get_skill("open_app")
        assert skill is not None
        assert skill["success_count"] >= 1

    def test_record_execution_success(self, registry):
        """Should record successful execution."""
        registry.register_skill("exec_test", "Test", "test")
        registry.record_skill_execution("exec_test", success=True, response_time_ms=200.0)
        skill = registry.get_skill("exec_test")
        assert skill["success_count"] == 1
        assert skill["total_calls"] == 1

    def test_record_execution_failure(self, registry):
        """Should record failed execution."""
        registry.register_skill("fail_test", "Test", "test")
        registry.record_skill_execution("fail_test", success=False, error_message="timeout")
        skill = registry.get_skill("fail_test")
        assert skill["failure_count"] == 1

    def test_teach_skill(self, registry):
        """Should teach a new user skill."""
        steps = [{"tool": "run_shell", "params": {"command": "echo hello"}}]
        result = registry.teach_skill("my_macro", "say hello", steps, "A greeting macro")
        assert result is True
        skill = registry.get_skill("my_macro")
        assert skill["source"] == "user_taught"

    def test_match_user_taught_skill(self, registry):
        """Should match a user-taught skill by trigger phrase."""
        steps = [{"tool": "control_media", "params": {"action": "play_pause"}}]
        registry.teach_skill("play_pause", "play music", steps)
        match = registry.match_user_taught_skill("play music please")
        assert match is not None
        assert match["name"] == "play_pause"

    def test_create_skill_chain(self, registry):
        """Should create a skill chain."""
        steps = [{"skill": "open_app"}, {"skill": "run_shell"}]
        result = registry.create_skill_chain("morning_routine", steps, ["morning"], "Daily morning routine")
        assert result is True

    def test_get_skill_chains(self, registry):
        """Should return all chains."""
        steps = [{"skill": "test"}]
        registry.create_skill_chain("chain_a", steps)
        chains = registry.get_skill_chains()
        assert len(chains) >= 1

    def test_analytics(self, registry):
        """Should return analytics."""
        registry.register_skill("analytics_test", "Test", "test")
        registry.record_skill_execution("analytics_test", success=True)
        analytics = registry.get_analytics()
        assert "total_skills" in analytics
        assert "success_rate" in analytics

    def test_contextual_suggestions(self, registry):
        """Should return suggestions based on time."""
        suggestions = registry.suggest_contextual_skills(hour=10)
        assert isinstance(suggestions, list)

    def test_skill_prompt_context(self, registry):
        """Should generate prompt context."""
        registry.register_skill("prompt_test", "Test skill", "test")
        ctx = registry.get_skill_prompt_context()
        assert isinstance(ctx, str)
