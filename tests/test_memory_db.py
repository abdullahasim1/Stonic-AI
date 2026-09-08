"""Tests for Memory DB — 5-Tier Living Memory Brain."""
import sys
import os
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.memory_db import memory_db


class TestMemoryDB:
    """Test core memory database operations."""

    def test_get_existing_fact(self):
        """Should retrieve known facts from database."""
        name = memory_db.get_fact("user_name")
        assert name is not None
        assert isinstance(name, str)

    def test_get_nonexistent_fact(self):
        """Should return None for unknown facts."""
        result = memory_db.get_fact("nonexistent_key_xyz_12345")
        assert result is None

    def test_save_and_retrieve_fact(self):
        """Should save a fact and retrieve it."""
        test_key = "_test_fact_key"
        test_value = "test_value_12345"
        memory_db.save_fact(test_key, test_value, category="test")
        retrieved = memory_db.get_fact(test_key)
        assert retrieved == test_value
        # Cleanup
        memory_db.delete_fact(test_key)

    def test_get_all_facts(self):
        """Should return a list of all facts."""
        facts = memory_db.get_all_facts()
        assert isinstance(facts, list)
        assert len(facts) > 0

    def test_get_facts_by_category(self):
        """Should filter facts by category."""
        facts = memory_db.get_facts_by_category("identity")
        assert isinstance(facts, list)

    def test_memory_health_score(self):
        """Should return a valid health score."""
        health = memory_db.get_memory_health_score()
        assert "overall_score" in health
        assert "health_grade" in health
        assert 0 <= health["overall_score"] <= 100

    def test_recent_conversations(self):
        """Should return recent conversations."""
        convos = memory_db.get_recent_conversations(limit=3)
        assert isinstance(convos, list)

    def test_save_message(self):
        """Should save a message without error."""
        result = memory_db.save_message("user", "test message for pytest", agent="TEST")
        assert result is True or result is None  # Some implementations return None

    def test_reinforce_fact(self):
        """Should reinforce a fact without error."""
        memory_db.reinforce_fact("user_name", boost=0.1)
        # No assertion needed — just ensure no crash

    def test_formatted_user_profile(self):
        """Should return a non-empty profile string."""
        profile = memory_db.get_formatted_user_profile()
        assert isinstance(profile, str)
        assert len(profile) > 0
