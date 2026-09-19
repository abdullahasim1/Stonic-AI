"""Tests for Learning Engine."""
import json
import pytest
from pathlib import Path
from services.learning_engine import LearningEngine


@pytest.fixture
def tmp_learning(tmp_path):
    """Create a temporary LearningEngine."""
    engine = LearningEngine()
    engine._mistakes_path = tmp_path / "mistakes.json"
    engine._feedback_path = tmp_path / "feedback.json"
    engine._suggestions_path = tmp_path / "suggestions.json"
    engine._mistakes = []
    engine._feedback = []
    engine._suggestions = []
    return engine


def test_learn_from_mistake(tmp_learning):
    result = tmp_learning.learn_from_mistake(
        command="run ls -la",
        error="Permission denied",
        tool="run_shell_command",
    )
    assert result["command"] == "run ls -la"
    assert result["tool"] == "run_shell_command"
    assert "Permission denied" in result["error"]
    assert result["lesson"] != ""


def test_extract_lesson_permission(tmp_learning):
    lesson = tmp_learning._extract_lesson("test", "Permission denied")
    assert "sudo" in lesson.lower() or "permission" in lesson.lower()


def test_extract_lesson_not_found(tmp_learning):
    lesson = tmp_learning._extract_lesson("test", "File not found")
    assert "not exist" in lesson.lower() or "check" in lesson.lower()


def test_extract_lesson_api_key(tmp_learning):
    lesson = tmp_learning._extract_lesson("test", "API key invalid 401")
    assert "api" in lesson.lower() or "key" in lesson.lower()


def test_record_feedback(tmp_learning):
    result = tmp_learning.record_feedback(
        command="open firefox",
        response="Opening Firefox...",
        rating="good",
    )
    assert result["rating"] == "good"
    assert result["applied"] is False


def test_record_negative_feedback(tmp_learning):
    result = tmp_learning.record_feedback(
        command="open firefox",
        response="I cannot do that",
        rating="bad",
        user_comment="Should open browser",
    )
    assert result["rating"] == "bad"
    assert result["user_comment"] == "Should open browser"


def test_detect_feedback_intent_positive(tmp_learning):
    assert tmp_learning.detect_feedback_intent("acha hai ye") == "good"
    assert tmp_learning.detect_feedback_intent("perfect") == "good"
    assert tmp_learning.detect_feedback_intent("shukriya") == "good"


def test_detect_feedback_intent_negative(tmp_learning):
    assert tmp_learning.detect_feedback_intent("ye galat hai") == "bad"
    assert tmp_learning.detect_feedback_intent("wrong answer") == "bad"
    assert tmp_learning.detect_feedback_intent("nahi ye theek nahi") == "bad"


def test_detect_feedback_intent_neutral(tmp_learning):
    assert tmp_learning.detect_feedback_intent("hello") is None
    assert tmp_learning.detect_feedback_intent("kya haal hai") is None


def test_get_correction_patterns(tmp_learning):
    tmp_learning.record_feedback("cmd1", "resp1", "bad", "correction needed")
    tmp_learning.record_feedback("cmd2", "resp2", "good")
    tmp_learning.record_feedback("cmd3", "resp3", "correction", "do this instead")
    
    patterns = tmp_learning.get_correction_patterns()
    assert len(patterns) == 2


def test_mark_feedback_applied(tmp_learning):
    result = tmp_learning.record_feedback("cmd", "resp", "bad")
    fid = result["id"]
    tmp_learning.mark_feedback_applied(fid)
    
    applied = [f for f in tmp_learning._feedback if f["id"] == fid]
    assert applied[0]["applied"] is True


def test_extract_context_coding(tmp_learning):
    facts = tmp_learning.extract_context_from_conversation(
        "ye code debug kar raha hoon",
        "Debugging your code..."
    )
    assert len(facts) > 0
    assert any(f["type"] == "activity_context" for f in facts)
    coding_fact = [f for f in facts if f["type"] == "activity_context"][0]
    assert "coding" in coding_fact["activities"]


def test_extract_context_emotional(tmp_learning):
    facts = tmp_learning.extract_context_from_conversation(
        "I am so tired today",
        "Take a break!"
    )
    emotional = [f for f in facts if f["type"] == "emotional_state"]
    assert len(emotional) > 0
    assert emotional[0]["state"] == "tired"


def test_generate_proactive_suggestions(tmp_learning):
    suggestions = tmp_learning.generate_proactive_suggestions()
    assert isinstance(suggestions, list)


def test_get_learning_summary(tmp_learning):
    tmp_learning.learn_from_mistake("cmd", "error", "tool")
    tmp_learning.record_feedback("cmd", "resp", "good")
    
    summary = tmp_learning.get_learning_summary()
    assert summary["total_mistakes"] == 1
    assert summary["total_feedback"] == 1
    assert "proactive_suggestions" in summary


def test_mark_mistake_resolved(tmp_learning):
    result = tmp_learning.learn_from_mistake("cmd", "error")
    mid = result["id"]
    tmp_learning.mark_mistake_resolved(mid)
    
    resolved = [m for m in tmp_learning._mistakes if m["id"] == mid]
    assert resolved[0]["resolved"] is True
