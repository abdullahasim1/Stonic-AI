# =========================================================
# LOCAL AI SYSTEM - Human-Like Learning & Emotion Understanding
# =========================================================
# 
# This package provides:
# 1. Emotion Detection (Neural Network based)
# 2. Conversation Memory (SQLite persistent)
# 3. Human-Like Response Generation
# 4. User Behavior Profiling
# 5. Adaptive Response Engine (Zero hardcoded - learns from LLM)
#
# All modules are integrated via local_ai_service.py
# =========================================================

from services.local_ai.emotion_detector import emotion_detector, LocalEmotionDetector
from services.local_ai.conversation_memory import conversation_memory, ConversationMemory
from services.local_ai.response_generator import response_generator, HumanLikeResponseGenerator
from services.local_ai.user_profiler import user_profiler, UserProfiler
from services.local_ai.adaptive_engine import adaptive_engine, AdaptiveResponseEngine

__all__ = [
    "emotion_detector",
    "LocalEmotionDetector",
    "conversation_memory",
    "ConversationMemory",
    "response_generator",
    "HumanLikeResponseGenerator",
    "user_profiler",
    "UserProfiler",
    "adaptive_engine",
    "AdaptiveResponseEngine",
]

print("Local AI System loaded: emotion_detector, conversation_memory, response_generator, user_profiler, adaptive_engine")
