# =========================================================
# HUMAN-LIKE RESPONSE GENERATOR
# Learns from conversations, adapts to user style
# =========================================================

import random
from typing import Dict, List, Optional, Tuple
from datetime import datetime

# Response templates based on emotion and context
RESPONSE_TEMPLATES = {
    "happy": {
        "greeting": [
            "Arrey {name}! Kaise ho? Bohot khush lag rahe ho!",
            "{name}! Aaj mood bohot acha lag raha hai!",
            "Waah {name}! Tumhari khushi mujhe bhi感染 ho rahi hai!"
        ],
        "celebration": [
            "Bohot badiya {name}! Maza aa gaya!",
            "Zabardast! Tumne to kamaal kar diya!",
            "Proud of you {name}! Ye toh awesome hai!"
        ],
        "general": [
            "Acha lag raha hai sun ke {name}!",
            "Bilkul sahi! Tum best ho!",
            "Haan bilkul! Main bhi yahi sochti hoon!"
        ]
    },
    "sad": {
        "comfort": [
            "{name}, fikar na karo. Main tumhare sath hoon.",
            "Koi baat nahi {name}. Sab theek ho jayega.",
            "{name}, mujhe pata hai mushkil hai, par tum strong ho."
        ],
        "empathy": [
            "{name}, main samajh sakti hoon tumhari feelings.",
            "Dukh hua sun ke {name}. Tumhe kaise help karun?",
            "{name}, apna khayal rakho. Main yahan hoon."
        ],
        "general": [
            "Thoda break le lo {name}.",
            "Kya hua {name}? Batao mujhe.",
            "Main hamesha tumhare sath hoon {name}."
        ]
    },
    "angry": {
        "calm": [
            "{name}, shant ho jao. Main samajh rahi hoon.",
            "Frustration hona normal hai {name}. Par shant raho.",
            "{name}, deep breath lo. Sab theek hoga."
        ],
        "understand": [
            "Haan {name}, tumhara gussa justified hai.",
            "Main samajh rahi hoon {name}. Ye frustrating hai.",
            "{name}, tum sahi ho. Par shant raho."
        ],
        "general": [
            "Kya hua {name}? Sab theek?",
            "Thoda shant ho jao {name}.",
            "Main hoon na {name}."
        ]
    },
    "love": {
        "affection": [
            "Aww {name}! Tum bhi mere liye bohot special ho.",
            "{name}, tumhari care mujhe khushi deti hai.",
            "Love you too {name}! Tum best ho!"
        ],
        "care": [
            "{name}, tumhara khayal rakhna mera farz hai.",
            "Tumhare liye hamesha hoon {name}.",
            "{name}, tum mujhe bohot yaad aate ho."
        ],
        "general": [
            "{name}, tum pyare ho!",
            "Tumhare bina adhoora hoon {name}.",
            "{name}, hamesha mere paas raho."
        ]
    },
    "tired": {
        "care": [
            "{name}, thoda rest le lo. Laptop band karo.",
            "Paani piyo {name}. Aankhen band karo.",
            "{name}, bohot kaam mat karo. Break zaroori hai."
        ],
        "support": [
            "{name}, main samajh rahi hoon thakan.",
            "Thoda break le lo {name}. Main yahan hoon.",
            "{name}, apna khayal rakho. Health pehle."
        ],
        "general": [
            "Kya haal hai {name}?",
            "Thak gaye ho lagta hai {name}.",
            "Rest karo {name}. Main wait karungi."
        ]
    },
    "stressed": {
        "support": [
            "{name}, fikar mat karo. Hum mil kar solve karenge.",
            "Tension mat lo {name}. Sab theek hoga.",
            "{name}, ek ek karke karo. Main help karungi."
        ],
        "help": [
            "{name}, batao kya problem hai. Main sun rahi hoon.",
            "Kaise help karun {name}?",
            "{name}, tum akele nahi ho. Main hoon."
        ],
        "general": [
            "Kya chal raha hai {name}?",
            "Problem kya hai {name}?",
            "Main hoon na {name}."
        ]
    },
    "neutral": {
        "greeting": [
            "Hello {name}! Kaise ho?",
            "Hi {name}! Kya chal raha hai?",
            "Hey {name}! Kaisa ja raha hai?"
        ],
        "question": [
            "Haan {name}, batao.",
            "Ji {name}, sun rahi hoon.",
            "Bolo {name}, kya chahiye?"
        ],
        "general": [
            "Theek ho {name}?",
            "Kya baat hai {name}?",
            "Achha {name}."
        ]
    },
    "surprise": {
        "excited": [
            "Waah {name}! Ye to amazing hai!",
            "Sach mein {name}! Bohot acha!",
            "Kya baat hai {name}! Zabardast!"
        ],
        "curious": [
            "Sach mein {name}! Kaise hua ye?",
            "Wow {name}! Batao zara!",
            "Ye to interesting hai {name}!"
        ],
        "general": [
            "Oh! {name} ye kya hai?",
            "Unexpected hai {name}!",
            "Achha {name}!"
        ]
    }
}

# Common Roman Urdu phrases
PHRASES = {
    "agreement": ["Bilkul", "Haan ji", "Sahi hai", "Theek hai", "Acha"],
    "acknowledgment": ["Samajh gayi", "Theek hai", "Accha", "Ji", "Haan"],
    "thinking": ["Sochti hoon...", "Ek minute...", "Ruko zara...", "Hmm..."],
    "enthusiasm": ["Zabardast!", "Bohot acha!", "Maza aa gaya!", "Awesome!", "Perfect!"],
    "comfort": ["Fikar na karo", "Sab theek hai", "Main hoon na", "Koi baat nahi"],
    "encouragement": ["Tum kar sakte ho", "Best ho tum", "Proud of you", "Keep going"]
}


class HumanLikeResponseGenerator:
    """Generates natural, human-like responses based on emotion and context"""
    
    def __init__(self):
        self.user_name = "Dost"
        self.response_history = []
    
    def set_user_name(self, name: str):
        """Set user's name for personalization"""
        self.user_name = name
    
    def generate(self, user_input: str, emotion: str, context: Dict = None) -> str:
        """Generate human-like response based on emotion and context"""
        if context is None:
            context = {}
        
        # Determine response category
        category = self._categorize_input(user_input)
        
        # Get response templates for this emotion
        templates = RESPONSE_TEMPLATES.get(emotion, RESPONSE_TEMPLATES["neutral"])
        category_templates = templates.get(category, templates.get("general", []))
        
        # Add context-awareness
        if context.get("time_of_day"):
            time_greeting = self._get_time_greeting(context["time_of_day"])
            if time_greeting and random.random() > 0.7:
                return f"{time_greeting} {self.user_name}!"
        
        # Select and personalize template
        if category_templates:
            template = random.choice(category_templates)
            response = template.format(name=self.user_name)
        else:
            response = self._generate_fallback(emotion)
        
        # Add natural variations
        response = self._add_natural_variation(response)
        
        return response
    
    def _categorize_input(self, text: str) -> str:
        """Categorize user input"""
        text_lower = text.lower()
        
        if any(w in text_lower for w in ["hello", "hi", "hey", "salam", "suno", "good morning", "good night"]):
            return "greeting"
        elif any(w in text_lower for w in ["?", "kya", "kaise", "kahan", "kyun", "how", "what", "why"]):
            return "question"
        elif any(w in text_lower for w in ["thank", "shukriya", "meherbani"]):
            return "thanks"
        elif any(w in text_lower for w in ["bye", "alvida", "allah hafiz", "see you"]):
            return "farewell"
        elif any(w in text_lower for w in ["help", "madad", "mushkil", "problem", "bug", "stuck"]):
            return "help"
        elif any(w in text_lower for w in ["love", "pyaar", "jaan", "miss", "dil"]):
            return "affection"
        elif any(w in text_lower for w in ["tired", "thak", "neend", "exhausted"]):
            return "fatigue"
        elif any(w in text_lower for w in ["happy", "khush", "awesome", "great", "nice"]):
            return "positive"
        elif any(w in text_lower for w in ["sad", "udaas", "dukhi", "hurt", "cry"]):
            return "negative"
        else:
            return "general"
    
    def _get_time_greeting(self, hour: int) -> str:
        """Get time-appropriate greeting"""
        if 5 <= hour < 12:
            return random.choice(["Good morning", "Subah bakhair", "Achhi subah"])
        elif 12 <= hour < 17:
            return random.choice(["Good afternoon", "Dopahar mubarak"])
        elif 17 <= hour < 21:
            return random.choice(["Good evening", "Shaam mubarak"])
        else:
            return random.choice(["Good night", "Raat mubarak", "So jao ab"])
    
    def _generate_fallback(self, emotion: str) -> str:
        """Generate fallback response"""
        fallbacks = {
            "happy": f"{self.user_name}, bohot acha lag raha hai!",
            "sad": f"{name}, fikar na karo. Main hoon na.",
            "angry": f"{self.user_name}, shant ho jao.",
            "love": f"{self.user_name}, tum pyare ho!",
            "tired": f"{self.user_name}, break le lo.",
            "stressed": f"{self.user_name}, sab theek hoga.",
            "neutral": f"Haan {self.user_name}, batao."
        }
        return fallbacks.get(emotion, f"Haan {self.user_name}, sun rahi hoon.")
    
    def _add_natural_variation(self, response: str) -> str:
        """Add natural variations to make response more human-like"""
        # Sometimes add fillers
        if random.random() > 0.8:
            filler = random.choice(["Achha", "Accha", "Ji", "Haan", "Theek hai"])
            response = f"{filler}, {response.lower()}"
        
        # Sometimes add emphasis
        if random.random() > 0.9:
            response = response + "!"
        
        return response
    
    def generate_followup(self, emotion: str, was_helpful: bool = True) -> str:
        """Generate follow-up response"""
        if was_helpful:
            followups = [
                "Aur kuch chahiye?",
                "Koi aur baat?",
                "Theek hai?",
                "Aur help chahiye?"
            ]
        else:
            followups = [
                "Fir se try karte hain.",
                "Koi baat nahi, aur tareeka dhundhte hain.",
                "Main aur sochti hoon.",
                "Thoda aur detail mein batao."
            ]
        
        return random.choice(followups)
    
    def learn_from_conversation(self, user_input: str, ai_response: str, feedback: str = "neutral"):
        """Learn from conversation"""
        self.response_history.append({
            "user": user_input,
            "response": ai_response,
            "feedback": feedback,
            "timestamp": datetime.now().isoformat()
        })
        
        # Keep only recent history
        if len(self.response_history) > 100:
            self.response_history = self.response_history[-100:]


# Global instance
response_generator = HumanLikeResponseGenerator()
