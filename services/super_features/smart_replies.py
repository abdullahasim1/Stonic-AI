# Smart Replies Feature
from typing import Dict, List
from services.super_features.base import get_db

class SmartReplies:
    TEMPLATES = {
        "greeting": ["Hey! Kaise ho?", "Hello! Kya haal hai?", "Hi! Sab theek?"],
        "question": ["Haan, bilkul!", "Nahi, mujhe nahi pata", "Sochta hoon..."],
        "thanks": ["Welcome!", "Koi baat nahi!", "Anytime!"],
        "farewell": ["Allah hafiz!", "Bye! Phir milte hain", "Alvida!"],
        "weather": ["Aaj mausam kaisa hai?", "Kal barish hogi kya?", "Temperature kitna hai?"],
        "default": ["Samajh gaya", "Theek hai", "Aage batao"]
    }

    def get_suggestions(self, context: str) -> Dict:
        ctx = context.lower()
        if any(w in ctx for w in ["hello", "hi", "hey", "salaam"]):
            cat = "greeting"
        elif any(w in ctx for w in ["?", "kya", "kaise"]):
            cat = "question"
        elif any(w in ctx for w in ["thanks", "shukriya"]):
            cat = "thanks"
        elif any(w in ctx for w in ["bye", "alvida"]):
            cat = "farewell"
        elif any(w in ctx for w in ["weather", "mausam"]):
            cat = "weather"
        else:
            cat = "default"
        return {"success": True, "suggestions": self.TEMPLATES.get(cat, self.TEMPLATES["default"]), "category": cat}
