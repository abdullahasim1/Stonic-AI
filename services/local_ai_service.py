# =========================================================
# LOCAL AI SERVICE - Human-Like Intelligence
# Combines emotion detection, memory, learning, and response
# =========================================================

import time
from typing import Dict, Optional
from services.local_ai.emotion_detector import emotion_detector
from services.local_ai.conversation_memory import conversation_memory
from services.local_ai.response_generator import response_generator
from services.local_ai.user_profiler import user_profiler


class LocalAIService:
    """Main service that makes Stonic AI human-like"""
    
    def __init__(self):
        self.initialized = True
        self.user_name = "Dost"
        print("Local AI Service initialized!")
    
    def set_user_name(self, name: str):
        """Set user name for personalization"""
        self.user_name = name
        response_generator.set_user_name(name)
    
    def process_message(self, user_input: str, context: Dict = None) -> Dict:
        """
        Process user message and generate human-like response
        
        Returns:
            Dict with emotion, response, and metadata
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
        
        # 4. Check for learned response
        learned_response = conversation_memory.get_best_response(user_input[:100], emotion)
        
        # 5. Generate response
        if learned_response and confidence > 0.7:
            response = learned_response
            source = "learned"
        else:
            response = response_generator.generate(user_input, emotion, context)
            source = "generated"
        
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
    
    def provide_feedback(self, user_input: str, ai_response: str, positive: bool):
        """Provide feedback on response quality"""
        quality = 0.8 if positive else 0.2
        
        # Learn from feedback
        conversation_memory.learn_response(
            context=user_input[:100],
            response=ai_response,
            emotion=emotion_detector.detect(user_input)["emotion"],
            quality=quality
        )
        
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
        return conversation_memory.get_stats()
    
    def get_conversation_history(self, limit: int = 20) -> list:
        """Get conversation history"""
        return conversation_memory.get_conversation_history(limit)


# Global instance
local_ai = LocalAIService()
