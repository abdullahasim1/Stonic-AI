# =========================================================
# LOCAL AI SERVICE - Human-Like Intelligence
# ZERO hardcoded responses - Pure learning from LLM
# All 6 Tiers: Semantic + Context + Conversation + 
#               Patterns + Preferences + Real-time Learning
# =========================================================

import time
from typing import Dict, Optional
from services.local_ai.emotion_detector import emotion_detector
from services.local_ai.conversation_memory import conversation_memory
from services.local_ai.response_generator import response_generator
from services.local_ai.user_profiler import user_profiler
from services.local_ai.enhanced_adaptive_engine import enhanced_engine


class LocalAIService:
    """
    Main service that makes Stonic AI human-like
    ZERO hardcoded responses - Everything learned from LLM
    All 6 Tiers implemented
    """
    
    def __init__(self):
        self.initialized = True
        self.user_name = "Dost"
        print("Local AI Service initialized! (Enhanced - All 6 Tiers)")
    
    def set_user_name(self, name: str):
        """Set user name for personalization"""
        self.user_name = name
        response_generator.set_user_name(name)
    
    def process_message(self, user_input: str, context: Dict = None) -> Dict:
        """
        Process user message and generate human-like response
        All 6 tiers are used here
        """
        if context is None:
            context = {}
        
        start_time = time.time()
        
        # 1. Detect emotion (neural network based)
        emotion_result = emotion_detector.detect(user_input)
        emotion = emotion_result["emotion"]
        confidence = emotion_result["confidence"]
        
        # 2. Track user behavior
        hour = context.get("hour", time.localtime().tm_hour)
        user_profiler.track_activity("message", details=user_input[:100])
        user_profiler.track_mood(emotion, confidence, user_input[:50])
        
        # 3. Analyze topic
        topic = self._extract_topic(user_input)
        
        # 4. Try to get enhanced response (All 6 tiers)
        enhanced_response = enhanced_engine.get_enhanced_response(
            user_input, emotion, context
        )
        
        # 5. Determine response source
        if enhanced_response:
            response = enhanced_response
            source = "enhanced_learned"
        else:
            # No good match found - will be handled by main agent
            response = None
            source = "needs_llm"
        
        # 6. Save to memory
        conversation_memory.save_conversation(
            role="user",
            content=user_input,
            emotion=emotion,
            topic=topic,
            session_id=context.get("session_id", "default")
        )
        
        # 7. Get response style
        response_style = emotion_detector.get_emotion_response(emotion)
        
        duration = time.time() - start_time
        
        return {
            "emotion": emotion,
            "emotion_confidence": confidence,
            "emotion_details": emotion_result.get("top3", []),
            "response": response,
            "response_source": source,
            "response_style": response_style,
            "topic": topic,
            "processing_time": round(duration, 3),
            "is_neural": emotion_result.get("is_neural", False)
        }
    
    def store_llm_response(self, user_input: str, llm_response: str, 
                          emotion: str, speech_text: str = None) -> bool:
        """
        Store LLM response for future adaptive use
        Called after successful LLM response
        All 6 tiers: Instant learning
        """
        try:
            context = {
                "hour": time.localtime().tm_hour,
                "timestamp": time.time()
            }
            
            # Tier 6: Instant learning
            return enhanced_engine.instant_learn(
                user_input=user_input,
                llm_response=llm_response,
                emotion=emotion,
                context=context
            )
        except Exception as e:
            print(f"Store LLM response error: {e}")
            return False
    
    def provide_feedback(self, user_input: str, ai_response: str, positive: bool):
        """
        Provide feedback on response quality
        Tier 6: Real-time learning from feedback
        """
        # Update response quality (real-time)
        enhanced_engine.update_response_quality(user_input, ai_response, positive)
        
        # Update user preferences (Tier 5)
        if positive:
            enhanced_engine.learn_user_preference('enthusiasm', 0.05, True)
        else:
            enhanced_engine.learn_user_preference('enthusiasm', 0.05, False)
        
        # Update communication style
        user_profiler.update_communication_style(
            "response_quality",
            ai_response[:50],
            positive
        )
        
        return {"success": True}
    
    def get_user_profile(self) -> Dict:
        """Get comprehensive user profile"""
        return user_profiler.get_full_profile()
    
    def get_memory_stats(self) -> Dict:
        """Get memory statistics"""
        stats = conversation_memory.get_stats()
        stats.update(enhanced_engine.get_stats())
        return stats
    
    def get_conversation_history(self, limit: int = 20) -> list:
        """Get conversation history"""
        return conversation_memory.get_conversation_history(limit)
    
    def _extract_topic(self, text: str) -> str:
        """Extract main topic from text"""
        text_lower = text.lower()
        
        topics = {
            "coding": ["code", "coding", "program", "python", "javascript", "bug", "debug"],
            "phone": ["phone", "mobile", "adb", "android", "whatsapp"],
            "system": ["system", "cpu", "ram", "memory", "linux", "server"],
            "weather": ["weather", "mausam", "barish", "temperature"],
            "personal": ["tired", "thak", "hungry", "bhook", "sleep", "neend"],
            "relationship": ["love", "pyaar", "miss", "jaan", "dil"],
            "work": ["work", "kaam", "office", "meeting", "project"]
        }
        
        for topic, keywords in topics.items():
            if any(w in text_lower for w in keywords):
                return topic
        
        return "general"


# Global instance
local_ai = LocalAIService()
