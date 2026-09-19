"""Tests for Soul Engine mood transitions."""
import pytest
from agents.soul_engine import MoodState, MOOD_KEYWORDS, MOOD_TRANSITIONS


def test_mood_states_exist():
    assert MoodState.CALM.value == "Calm"
    assert MoodState.HAPPY.value == "Happy"
    assert MoodState.EMPATHETIC.value == "Empathetic"
    assert MoodState.PLAYFUL.value == "Playful"
    assert MoodState.URGENT.value == "Urgent"


def test_mood_keywords():
    assert len(MOOD_KEYWORDS) > 0
    assert "happy" in [k.value.lower() for k in MOOD_KEYWORDS.keys()]
    assert "calm" in [k.value.lower() for k in MOOD_KEYWORDS.keys()]


def test_mood_transitions():
    for mood in MoodState:
        if mood in MOOD_TRANSITIONS:
            transitions = MOOD_TRANSITIONS[mood]
            total_weight = sum(transitions.values())
            assert 0.8 <= total_weight <= 1.2, f"Transitions for {mood} don't sum to ~1.0"


def test_mood_keywords_detection():
    sad_words = MOOD_KEYWORDS.get(MoodState.EMPATHETIC, [])
    assert "sad" in sad_words or "tired" in sad_words
    
    happy_words = MOOD_KEYWORDS.get(MoodState.HAPPY, [])
    assert "great" in happy_words or "good" in happy_words
    
    urgent_words = MOOD_KEYWORDS.get(MoodState.URGENT, [])
    assert "emergency" in urgent_words or "urgent" in urgent_words


def test_all_moods_have_transitions():
    for mood in MoodState:
        assert mood in MOOD_TRANSITIONS, f"Missing transitions for {mood}"
