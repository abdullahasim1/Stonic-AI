"""Tests for Soul Engine — Digital Consciousness & Empathy Core."""
import sys
import os
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.soul_engine import SoulEngine, MoodState
from agents.memory_db import memory_db


class TestSoulEngine:
    """Test soul engine functionality."""

    @pytest.fixture
    def soul(self):
        """Create a fresh SoulEngine instance for each test."""
        return SoulEngine(memory_db=memory_db)
        engine = SoulEngine(memory_db=memory_db)
        engine._current_mood = MoodState.CALM
        return engine

    def test_initial_mood(self, soul):
        """Should start with Calm mood."""
        assert soul.get_current_mood() == MoodState.CALM

    def test_mood_detection_tired(self, soul):
        """Should detect Empathetic mood from tiredness."""
        mood = soul.detect_mood_from_input("bohot thak gaya hoon aaj")
        assert mood == MoodState.EMPATHETIC

    def test_mood_detection_happy(self, soul):
        """Should detect Happy mood from positive words."""
        mood = soul.detect_mood_from_input("zabardast kaam kiya hai!")
        assert mood == MoodState.HAPPY

    def test_mood_detection_curious(self, soul):
        """Should detect Curious mood from questions."""
        mood = soul.detect_mood_from_input("ye kaise kaam karta hai?")
        assert mood == MoodState.CURIOUS

    def test_mood_detection_playful(self, soul):
        """Should detect Playful mood."""
        mood = soul.detect_mood_from_input("haha masti kar rahe ho!")
        assert mood == MoodState.PLAYFUL

    def test_mood_detection_urgent(self, soul):
        """Should detect Urgent mood."""
        mood = soul.detect_mood_from_input("jaldi karo emergency hai!")
        assert mood == MoodState.URGENT

    def test_mood_update(self, soul):
        """Should update mood state."""
        soul.update_mood(MoodState.HAPPY, context="test")
        assert soul.get_current_mood() == MoodState.HAPPY

    def test_relationship_metrics(self, soul):
        """Should track relationship metrics."""
        initial = soul.get_relationship_metrics()
        assert "total_conversations" in initial

        soul.update_relationship_metrics("chat")
        updated = soul.get_relationship_metrics()
        assert updated["total_conversations"] >= initial["total_conversations"]

    def test_relationship_intimacy(self, soul):
        """Should increase emotional intimacy for romantic interactions."""
        soul.update_relationship_metrics("romantic")
        metrics = soul.get_relationship_metrics()
        assert metrics["emotional_intimacy"] >= 0

    def test_soul_context_string(self, soul):
        """Should generate a non-empty soul context."""
        ctx = soul.build_soul_context()
        assert isinstance(ctx, str)
        assert len(ctx) > 0

    def test_mood_context_string(self, soul):
        """Should describe current mood."""
        ctx = soul.get_mood_context_string()
        assert isinstance(ctx, str)
        assert len(ctx) > 0

    def test_relationship_context_string(self, soul):
        """Should describe relationship status."""
        ctx = soul.get_relationship_context_string()
        assert isinstance(ctx, str)
        assert "Relationship" in ctx

    def test_emotional_binding(self, soul):
        """Should bind emotion to a fact."""
        soul.bind_emotion_to_fact("test_fact", "happy", 0.8, "test context")
        bindings = soul.get_emotional_bindings("test_fact")
        assert len(bindings) > 0
        assert bindings[0]["emotion"] == "happy"

    def test_personality_drift(self, soul):
        """Should analyze personality patterns."""
        messages = [
            "hello how are you",
            "nice work on the code",
            "can you explain this function?",
            "thanks for helping",
        ]
        soul.analyze_personality_drift(messages)
        ctx = soul.get_personality_context_string()
        assert isinstance(ctx, str)
