# =========================================================
# LOCAL EMOTION DETECTOR - Neural Network Based
# Understands Roman Urdu + English emotions
# =========================================================

import numpy as np

# torch/transformers are OPTIONAL: the neural emotion model uses them,
# but the detector must still import (and the backend must still boot)
# on machines without the heavy ML stack — keyword fallback then applies.
try:
    import torch
    import torch.nn as nn
    from transformers import AutoTokenizer, AutoModel
    TORCH_AVAILABLE = True
except ImportError:
    torch = None
    nn = None
    AutoTokenizer = None
    AutoModel = None
    TORCH_AVAILABLE = False
from pathlib import Path
from typing import Dict, List, Tuple

# Emotion categories
EMOTIONS = ["happy", "sad", "angry", "fear", "surprise", "disgust", "neutral", "love", "tired", "stressed"]

# Roman Urdu emotion keywords for training data
ROMAN_URDU_KEYWORDS = {
    "happy": ["khush", "awesome", "zabardast", "great", "nice", "perfect", "mubarak", "best", "amazing", "wonderful", "yay", "woo"],
    "sad": ["udaas", "sad", "dukhi", "miss", "rona", "cry", "hurt", "pain", "dard", "loss", "alonely"],
    "angry": ["gussa", "angry", "mad", "frustrate", "annoy", "hate", "irritate", "krodh"],
    "fear": ["darr", "fear", "scary", "terrify", "anxious", "worry", "fikar", "nervous"],
    "surprise": ["wow", "surprise", "shock", "amazing", "unexpected", "acha", "sachi"],
    "disgust": ["disgusting", "gross", "yuck", "eww", "nasty", "ghinauna"],
    "neutral": ["theek", "ok", "fine", "normal", "acha", "haan", "ji"],
    "love": ["love", "pyaar", "jaan", "dil", "heart", "miss you", "tumhari", "tumhara"],
    "tired": ["thak", "tired", "exhausted", "neend", "sleepy", "fatigue", "hausta"],
    "stressed": ["stress", "tension", "problem", "bug", "stuck", "difficult", "mushkil", "masla"]
}

if TORCH_AVAILABLE:
    class EmotionNN(nn.Module):
        """Neural Network for emotion classification"""
    
        def __init__(self, input_size=384, hidden_size=128, num_classes=10):
            super(EmotionNN, self).__init__()
            self.network = nn.Sequential(
                nn.Linear(input_size, hidden_size),
                nn.ReLU(),
                nn.Dropout(0.3),
                nn.Linear(hidden_size, hidden_size // 2),
                nn.ReLU(),
                nn.Dropout(0.2),
                nn.Linear(hidden_size // 2, num_classes)
            )
    
        def forward(self, x):
            return self.network(x)
else:
    # torch not installed — neural path disabled; LocalEmotionDetector
    # runs on its keyword fallback and never instantiates this class.
    EmotionNN = None


class LocalEmotionDetector:
    """Local neural network emotion detector - No API needed"""
    
    def __init__(self):
        self.model = None
        self.tokenizer = None
        self.emotion_model = None
        self.device = torch.device("cpu") if TORCH_AVAILABLE else None
        _project_root = Path(__file__).parent.parent.parent
        self.model_path = _project_root / "data" / "emotion_model.pt"
        self.training_data_path = _project_root / "data" / "emotion_training.json"
        
        # Load or create model
        self._load_model()
    
    def _load_model(self):
        """Load pre-trained model or create new one"""
        if not TORCH_AVAILABLE:
            print("torch/transformers not installed - neural emotion model disabled")
            self._create_fallback_detector()
            return
        try:
            # Load sentence transformer for embeddings
            print("Loading sentence transformer...")
            self.tokenizer = AutoTokenizer.from_pretrained("sentence-transformers/all-MiniLM-L6-v2")
            self.embed_model = AutoModel.from_pretrained("sentence-transformers/all-MiniLM-L6-v2")
            print("Sentence transformer loaded!")
            
            # Create or load emotion classifier
            self.emotion_model = EmotionNN(input_size=384, hidden_size=128, num_classes=len(EMOTIONS))
            
            if self.model_path.exists():
                print("Loading pre-trained emotion model...")
                self.emotion_model.load_state_dict(torch.load(self.model_path, map_location=self.device))
                print("Emotion model loaded!")
            else:
                print("Creating new emotion model (will train on first run)")
                self._train_initial_model()
            
            self.emotion_model.eval()
            
        except Exception as e:
            print(f"Error loading model: {e}")
            self._create_fallback_detector()
    
    def _create_fallback_detector(self):
        """Create keyword-based fallback if model fails"""
        self.model = None
        print("Using keyword-based emotion detection as fallback")
    
    def _get_embedding(self, text: str) -> np.ndarray:
        """Get sentence embedding using transformer"""
        if not TORCH_AVAILABLE or getattr(self, 'tokenizer', None) is None or getattr(self, 'embed_model', None) is None:
            return np.zeros(384)
        try:
            inputs = self.tokenizer(text, return_tensors="pt", truncation=True, max_length=128, padding=True)
            with torch.no_grad():
                outputs = self.embed_model(**inputs)
            # Mean pooling
            attention_mask = inputs['attention_mask']
            token_embeddings = outputs.last_hidden_state
            input_mask_expanded = attention_mask.unsqueeze(-1).expand(token_embeddings.size()).float()
            embeddings = torch.sum(token_embeddings * input_mask_expanded, 1) / torch.clamp(input_mask_expanded.sum(1), min=1e-9)
            return embeddings.numpy().flatten()
        except Exception:
            return np.zeros(384)
    
    def _train_initial_model(self):
        """Train model with initial Roman Urdu + English data"""
        training_data = self._generate_training_data()
        
        X = []
        y = []
        
        for text, label in training_data:
            embedding = self._get_embedding(text)
            X.append(embedding)
            y.append(EMOTIONS.index(label))
        
        X = torch.FloatTensor(np.array(X))
        y = torch.LongTensor(y)
        
        # Train
        optimizer = torch.optim.Adam(self.emotion_model.parameters(), lr=0.001)
        criterion = nn.CrossEntropyLoss()
        
        self.emotion_model.train()
        for epoch in range(50):
            optimizer.zero_grad()
            outputs = self.emotion_model(X)
            loss = criterion(outputs, y)
            loss.backward()
            optimizer.step()
        
        self.emotion_model.eval()
        
        # Save model
        self.model_path.parent.mkdir(parents=True, exist_ok=True)
        torch.save(self.emotion_model.state_dict(), self.model_path)
        print(f"Emotion model trained and saved! Loss: {loss.item():.4f}")
    
    def _generate_training_data(self) -> List[Tuple[str, str]]:
        """Generate training data from keywords and patterns"""
        data = []
        
        for emotion, keywords in ROMAN_URDU_KEYWORDS.items():
            for keyword in keywords:
                # Add keyword alone
                data.append((keyword, emotion))
                # Add with common patterns
                data.append((f"main {keyword} hoon", emotion))
                data.append((f"mujhe {keyword} ho raha hai", emotion))
                data.append((f"ye {keyword} hai", emotion))
                data.append((f"kya {keyword}", emotion))
        
        # Add common conversation patterns
        patterns = [
            ("hello kaise ho", "neutral"),
            ("good morning", "happy"),
            ("good night", "neutral"),
            ("thank you so much", "happy"),
            ("please help me", "stressed"),
            ("i love you", "love"),
            ("i hate you", "angry"),
            ("i am tired", "tired"),
            ("i am scared", "fear"),
            ("this is amazing", "surprise"),
            ("kya kar rahe ho", "neutral"),
            ("kahan ho", "neutral"),
            ("kab milenge", "love"),
            ("miss you", "love"),
            ("take care", "love"),
            ("all the best", "happy"),
            ("congratulations", "happy"),
            ("oh no", "surprise"),
            ("what happened", "surprise"),
            ("help me please", "stressed"),
            ("i need help", "stressed"),
            ("problem hai", "stressed"),
            ("bug hai code mein", "stressed"),
            ("thak gaya hoon", "tired"),
            ("neend aa rahi hai", "tired"),
            ("bohot kaam hai", "stressed"),
            ("aaj ka din acha tha", "happy"),
            ("bohot khush hoon", "happy"),
            ("maza aa gaya", "happy"),
            ("zabardast", "happy"),
            ("bilkul theek", "neutral"),
            ("haan ji", "neutral"),
            ("theek hai", "neutral"),
        ]
        
        for text, emotion in patterns:
            data.append((text, emotion))
        
        return data
    
    def detect(self, text: str) -> Dict:
        """Detect emotion from text"""
        if self.model is None and self.emotion_model is None:
            return self._keyword_fallback(text)
        
        try:
            embedding = self._get_embedding(text)
            tensor = torch.FloatTensor(embedding).unsqueeze(0)
            
            with torch.no_grad():
                output = self.emotion_model(tensor)
                probs = torch.softmax(output, dim=1)
                pred_idx = torch.argmax(probs, dim=1).item()
                confidence = probs[0][pred_idx].item()
            
            emotion = EMOTIONS[pred_idx]
            
            # Get top 3 emotions
            top3_probs, top3_idx = torch.topk(probs, 3)
            top3 = [(EMOTIONS[idx.item()], prob.item()) for idx, prob in zip(top3_idx[0], top3_probs[0])]
            
            return {
                "emotion": emotion,
                "confidence": round(confidence, 3),
                "top3": top3,
                "is_neural": True
            }
            
        except Exception:
            return self._keyword_fallback(text)
    
    def _keyword_fallback(self, text: str) -> Dict:
        """Keyword-based fallback detection"""
        text_lower = text.lower()
        scores = {emotion: 0 for emotion in EMOTIONS}
        
        for emotion, keywords in ROMAN_URDU_KEYWORDS.items():
            for keyword in keywords:
                if keyword in text_lower:
                    scores[emotion] += 1
        
        if max(scores.values()) == 0:
            return {"emotion": "neutral", "confidence": 0.5, "top3": [("neutral", 0.5)], "is_neural": False}
        
        sorted_emotions = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        top3 = [(e, s/max(scores.values())) for e, s in sorted_emotions[:3]]
        
        return {
            "emotion": sorted_emotions[0][0],
            "confidence": round(sorted_emotions[0][1] / max(scores.values()), 3),
            "top3": top3,
            "is_neural": False
        }
    
    def learn_from_feedback(self, text: str, correct_emotion: str):
        """Learn from user feedback"""
        if correct_emotion not in EMOTIONS or not TORCH_AVAILABLE or self.emotion_model is None:
            return False
        
        try:
            # Add to training data
            embedding = self._get_embedding(text)
            tensor = torch.FloatTensor(embedding).unsqueeze(0)
            target = torch.LongTensor([EMOTIONS.index(correct_emotion)])
            
            # Fine-tune
            self.emotion_model.train()
            optimizer = torch.optim.Adam(self.emotion_model.parameters(), lr=0.0001)
            criterion = nn.CrossEntropyLoss()
            
            optimizer.zero_grad()
            output = self.emotion_model(tensor)
            loss = criterion(output, target)
            loss.backward()
            optimizer.step()
            
            self.emotion_model.eval()
            
            # Save updated model
            torch.save(self.emotion_model.state_dict(), self.model_path)
            
            return True
        except Exception:
            return False
    
    def get_emotion_response(self, emotion: str) -> str:
        """Get appropriate response style for emotion"""
        responses = {
            "happy": "Enthusiastic, warm, celebratory",
            "sad": "Comforting, empathetic, gentle",
            "angry": "Calm, understanding, de-escalating",
            "fear": "Reassuring, supportive, calming",
            "surprise": "Excited, curious, engaged",
            "disgust": "Understanding, validating",
            "neutral": "Friendly, conversational",
            "love": "Affectionate, warm, caring",
            "tired": "Caring, gentle, suggesting rest",
            "stressed": "Supportive, helpful, calming"
        }
        return responses.get(emotion, "Friendly, conversational")


# Global instance
emotion_detector = LocalEmotionDetector()
