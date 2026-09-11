# =========================================================
# ENHANCED ADAPTIVE RESPONSE ENGINE - ALL 6 TIERS
# Zero hardcoded responses - Pure learning from LLM
# =========================================================

import sqlite3
import json
import time
import re
import hashlib
import pickle
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, timedelta
from collections import deque
from dataclasses import dataclass, field
import numpy as np

PROJECT_ROOT = Path(__file__).parent.parent.parent
DB_PATH = PROJECT_ROOT / "data" / "local_ai.db"


@dataclass
class ConversationTurn:
    """Single turn in conversation"""
    user_input: str
    ai_response: str
    emotion: str
    timestamp: float
    topic: str = ""
    quality: float = 0.5


@dataclass
class UserPreferences:
    """User's learned preferences"""
    formality: float = 0.5      # 0=casual, 1=formal
    enthusiasm: float = 0.5     # 0=calm, 1=excited
    length: float = 0.5         # 0=short, 1=detailed
    emoji_use: float = 0.0      # 0=no emoji, 1=emoji
    urdu_ratio: float = 0.7     # 0=english, 1=urdu
    caring_level: float = 0.6   # 0=neutral, 1=very caring
    humor_level: float = 0.4    # 0=serious, 1=playful


class EnhancedAdaptiveEngine:
    """
    All 6 Tiers Implementation:
    1. Semantic Similarity (sentence-transformers)
    2. Context-Aware Retrieval
    3. Conversation Context
    4. Response Generation from Patterns
    5. User Preference Learning
    6. Real-time Learning
    """
    
    def __init__(self):
        self.db_path = DB_PATH
        self._init_db()
        
        # Tier 1: Semantic similarity
        self._embedding_model = None
        self._embedding_cache = {}
        
        # Tier 3: Conversation context
        self.conversation_history: deque = deque(maxlen=20)
        self.current_topics: deque = deque(maxlen=10)
        self.mood_flow: deque = deque(maxlen=10)
        
        # Tier 5: User preferences
        self.user_preferences = UserPreferences()
        
        # Variety tracking
        self.recent_responses: deque = deque(maxlen=15)
        
        print("Enhanced Adaptive Engine initialized (All 6 Tiers)")
    
    def _init_db(self):
        """Initialize enhanced database tables"""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.db_path))
        try:
            c = conn.cursor()
            
            # Tier 1: Add embedding column to adaptive_responses
            c.execute("""CREATE TABLE IF NOT EXISTS enhanced_responses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_input TEXT NOT NULL,
                response TEXT NOT NULL,
                speech_text TEXT,
                emotion TEXT,
                context TEXT,
                user_style TEXT,
                response_type TEXT,
                embedding BLOB,
                quality_score REAL DEFAULT 0.8,
                times_used INTEGER DEFAULT 0,
                times_positive INTEGER DEFAULT 0,
                times_negative INTEGER DEFAULT 0,
                created_at REAL DEFAULT CURRENT_TIMESTAMP,
                last_used_at REAL DEFAULT CURRENT_TIMESTAMP
            )""")
            
            # Tier 2: Context tracking
            c.execute("""CREATE TABLE IF NOT EXISTS context_scores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                response_id INTEGER,
                input_similarity REAL,
                emotion_match REAL,
                time_match REAL,
                context_match REAL,
                total_score REAL,
                used_at REAL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (response_id) REFERENCES enhanced_responses(id)
            )""")
            
            # Tier 3: Conversation history
            c.execute("""CREATE TABLE IF NOT EXISTS conversation_turns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_input TEXT NOT NULL,
                ai_response TEXT NOT NULL,
                emotion TEXT,
                topic TEXT,
                quality REAL DEFAULT 0.5,
                timestamp REAL DEFAULT CURRENT_TIMESTAMP
            )""")
            
            # Tier 4: Response patterns
            c.execute("""CREATE TABLE IF NOT EXISTS response_templates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                template_type TEXT NOT NULL,
                template_text TEXT NOT NULL,
                emotion TEXT,
                usage_count INTEGER DEFAULT 1,
                avg_quality REAL DEFAULT 0.5,
                created_at REAL DEFAULT CURRENT_TIMESTAMP
            )""")
            
            # Tier 5: User preferences
            c.execute("""CREATE TABLE IF NOT EXISTS user_preferences (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pref_name TEXT UNIQUE NOT NULL,
                pref_value REAL DEFAULT 0.5,
                confidence REAL DEFAULT 0.5,
                updated_at REAL DEFAULT CURRENT_TIMESTAMP
            )""")
            
            # Tier 6: Learning events
            c.execute("""CREATE TABLE IF NOT EXISTS learning_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT NOT NULL,
                event_data TEXT NOT NULL,
                impact_score REAL DEFAULT 0.0,
                timestamp REAL DEFAULT CURRENT_TIMESTAMP
            )""")
            
            conn.commit()
        finally:
            conn.close()
    
    # =========================================================
    # TIER 1: SEMANTIC SIMILARITY
    # =========================================================
    
    def _get_embedding_model(self):
        """Lazy load sentence-transformers model"""
        if self._embedding_model is None:
            try:
                from sentence_transformers import SentenceTransformer
                print("Loading sentence-transformers model...")
                self._embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
                print("Sentence-transformers model loaded!")
            except Exception as e:
                print(f"Warning: Could not load sentence-transformers: {e}")
                return None
        return self._embedding_model
    
    def _get_embedding(self, text: str) -> Optional[np.ndarray]:
        """Get embedding for text"""
        # Check cache first
        if text in self._embedding_cache:
            return self._embedding_cache[text]
        
        model = self._get_embedding_model()
        if model is None:
            return None
        
        try:
            embedding = model.encode(text, convert_to_numpy=True)
            self._embedding_cache[text] = embedding
            return embedding
        except Exception:
            return None
    
    def _compute_cosine_similarity(self, emb1: np.ndarray, emb2: np.ndarray) -> float:
        """Compute cosine similarity between embeddings"""
        if emb1 is None or emb2 is None:
            return 0.0
        
        dot_product = np.dot(emb1, emb2)
        norm1 = np.linalg.norm(emb1)
        norm2 = np.linalg.norm(emb2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return float(dot_product / (norm1 * norm2))
    
    def _serialize_embedding(self, embedding: np.ndarray) -> bytes:
        """Serialize embedding to bytes for storage"""
        return pickle.dumps(embedding)
    
    def _deserialize_embedding(self, data: bytes) -> Optional[np.ndarray]:
        """Deserialize embedding from bytes"""
        try:
            return pickle.loads(data)
        except Exception:
            return None
    
    # =========================================================
    # TIER 2: CONTEXT-AWARE RETRIEVAL
    # =========================================================
    
    def _calculate_time_match(self, response_context: str, current_hour: int) -> float:
        """Calculate time-based matching score"""
        try:
            ctx = json.loads(response_context) if response_context else {}
            response_hour = ctx.get('hour', 12)
            
            # Calculate hour difference (considering wrap-around)
            diff = min(abs(current_hour - response_hour), 24 - abs(current_hour - response_hour))
            
            # Score: same hour = 1.0, 6 hours apart = 0.5, 12 hours apart = 0.0
            return max(0.0, 1.0 - (diff / 12.0))
        except Exception:
            return 0.5
    
    def _calculate_emotion_match(self, response_emotion: str, current_emotion: str) -> float:
        """Calculate emotion matching score"""
        # Emotion compatibility matrix
        compatibility = {
            ('happy', 'happy'): 1.0,
            ('happy', 'neutral'): 0.7,
            ('sad', 'sad'): 1.0,
            ('sad', 'empathetic'): 0.9,
            ('angry', 'calm'): 0.8,
            ('stressed', 'empathetic'): 0.9,
            ('tired', 'caring'): 0.9,
            ('love', 'love'): 1.0,
            ('love', 'happy'): 0.8,
            ('neutral', 'neutral'): 1.0,
        }
        
        key = (response_emotion.lower(), current_emotion.lower())
        reverse_key = (current_emotion.lower(), response_emotion.lower())
        
        return compatibility.get(key, compatibility.get(reverse_key, 0.5))
    
    def _calculate_context_match(self, response_context: str, current_context: Dict) -> float:
        """Calculate overall context matching score"""
        try:
            ctx = json.loads(response_context) if response_context else {}
            
            scores = []
            
            # Time match
            if 'hour' in ctx and 'hour' in current_context:
                scores.append(self._calculate_time_match(response_context, current_context['hour']))
            
            # Topic match (if available)
            if 'topic' in ctx and 'topic' in current_context:
                if ctx['topic'] == current_context['topic']:
                    scores.append(1.0)
                else:
                    scores.append(0.3)
            
            return np.mean(scores) if scores else 0.5
        except Exception:
            return 0.5
    
    # =========================================================
    # TIER 3: CONVERSATION CONTEXT
    # =========================================================
    
    def add_conversation_turn(self, user_input: str, ai_response: str, 
                             emotion: str, topic: str = "", quality: float = 0.5):
        """Add a turn to conversation history"""
        turn = ConversationTurn(
            user_input=user_input,
            ai_response=ai_response,
            emotion=emotion,
            timestamp=time.time(),
            topic=topic,
            quality=quality
        )
        
        self.conversation_history.append(turn)
        self.mood_flow.append(emotion)
        
        if topic:
            self.current_topics.append(topic)
        
        # Store in database
        self._store_conversation_turn(turn)
    
    def _store_conversation_turn(self, turn: ConversationTurn):
        """Store conversation turn in database"""
        try:
            conn = sqlite3.connect(str(self.db_path))
            try:
                c = conn.cursor()
                
                c.execute("""INSERT INTO conversation_turns 
                            (user_input, ai_response, emotion, topic, quality, timestamp)
                            VALUES (?, ?, ?, ?, ?, ?)""",
                         (turn.user_input, turn.ai_response, turn.emotion, 
                          turn.topic, turn.quality, turn.timestamp))
                
                conn.commit()
            finally:
                conn.close()
        except Exception:
            pass
    
    def _get_conversation_context(self) -> Dict:
        """Get current conversation context"""
        context = {
            'recent_inputs': [],
            'recent_responses': [],
            'recent_emotions': [],
            'topics_discussed': [],
            'turn_count': len(self.conversation_history),
            'avg_quality': 0.0
        }
        
        if self.conversation_history:
            recent = list(self.conversation_history)[-5:]  # Last 5 turns
            context['recent_inputs'] = [t.user_input for t in recent]
            context['recent_responses'] = [t.ai_response for t in recent]
            context['recent_emotions'] = [t.emotion for t in recent]
            context['avg_quality'] = np.mean([t.quality for t in recent])
        
        context['topics_discussed'] = list(self.current_topics)
        
        return context
    
    def _analyze_conversation_flow(self) -> Dict:
        """Analyze conversation flow for better responses"""
        analysis = {
            'is_greeting': False,
            'is_continuation': False,
            'topic_changed': False,
            'mood_shift': False,
            'needs_comfort': False,
            'needs_enthusiasm': False
        }
        
        if len(self.conversation_history) < 2:
            return analysis
        
        last_turn = self.conversation_history[-1]
        prev_turn = self.conversation_history[-2]
        
        # Check if greeting
        greeting_words = ['hello', 'hi', 'hey', 'salam', 'subah', 'shaam']
        if any(w in last_turn.user_input.lower() for w in greeting_words):
            analysis['is_greeting'] = True
        
        # Check if continuation (same topic)
        if last_turn.topic == prev_turn.topic and last_turn.topic:
            analysis['is_continuation'] = True
        
        # Check if topic changed
        if last_turn.topic != prev_turn.topic:
            analysis['topic_changed'] = True
        
        # Check mood shift
        if last_turn.emotion != prev_turn.emotion:
            analysis['mood_shift'] = True
        
        # Check if needs comfort (user was sad/stressed)
        negative_emotions = ['sad', 'stressed', 'angry', 'tired']
        if any(e in negative_emotions for e in list(self.mood_flow)[-3:]):
            analysis['needs_comfort'] = True
        
        # Check if needs enthusiasm (user was happy)
        if list(self.mood_flow)[-1] == 'happy':
            analysis['needs_enthusiasm'] = True
        
        return analysis
    
    # =========================================================
    # TIER 4: RESPONSE GENERATION FROM PATTERNS
    # =========================================================
    
    def _extract_patterns_from_response(self, response: str, emotion: str) -> List[Dict]:
        """Extract reusable patterns from response"""
        patterns = []
        
        # Pattern types
        pattern_types = {
            'greeting': ['hello', 'hi', 'hey', 'salam', 'subah', 'shaam'],
            'care': ['fikar', 'khayal', 'break', 'rest', 'paani', 'aaram'],
            'comfort': ['hoon na', 'sath', 'worry', 'tension', 'stress'],
            'encouragement': ['best', 'proud', 'awesome', 'zabardast', 'acha'],
            'playful': ['hehe', 'haha', 'maza', 'fun', 'joke'],
            'affection': ['jaan', 'love', 'pyaar', 'miss', 'dil']
        }
        
        response_lower = response.lower()
        
        for ptype, keywords in pattern_types.items():
            if any(w in response_lower for w in keywords):
                # Extract the phrase containing the keyword
                for keyword in keywords:
                    if keyword in response_lower:
                        # Find surrounding words
                        idx = response_lower.index(keyword)
                        start = max(0, idx - 20)
                        end = min(len(response), idx + len(keyword) + 20)
                        phrase = response[start:end].strip()
                        
                        patterns.append({
                            'type': ptype,
                            'phrase': phrase,
                            'emotion': emotion,
                            'full_response': response[:100]
                        })
                        break
        
        return patterns
    
    def _store_pattern(self, pattern: Dict):
        """Store pattern in database"""
        try:
            conn = sqlite3.connect(str(self.db_path))
            try:
                c = conn.cursor()
                
                c.execute("""INSERT INTO response_templates 
                            (template_type, template_text, emotion)
                            VALUES (?, ?, ?)""",
                         (pattern['type'], pattern['phrase'], pattern['emotion']))
                
                conn.commit()
            finally:
                conn.close()
        except Exception:
            pass
    
    def _generate_from_patterns(self, emotion: str, context: Dict) -> Optional[str]:
        """Generate response from learned patterns"""
        try:
            conn = sqlite3.connect(str(self.db_path))
            try:
                c = conn.cursor()
                
                # Get templates for this emotion
                c.execute("""SELECT template_text, avg_quality 
                            FROM response_templates 
                            WHERE emotion = ? 
                            ORDER BY avg_quality DESC, usage_count DESC
                            LIMIT 10""", (emotion,))
                
                templates = c.fetchall()
            finally:
                conn.close()
            
            if not templates:
                return None
            
            # Select best template
            template = templates[0][0]
            
            # Add user name if available
            user_name = self.user_preferences.urdu_ratio > 0.5 and "jaan" or "friend"
            
            # Generate response
            response = f"{template}, {user_name}!"
            
            return response
            
        except Exception:
            return None
    
    # =========================================================
    # TIER 5: USER PREFERENCE LEARNING
    # =========================================================
    
    def _load_user_preferences(self):
        """Load user preferences from database"""
        try:
            conn = sqlite3.connect(str(self.db_path))
            try:
                c = conn.cursor()
                
                c.execute("SELECT pref_name, pref_value FROM user_preferences")
                rows = c.fetchall()
                
                for name, value in rows:
                    if hasattr(self.user_preferences, name):
                        setattr(self.user_preferences, name, value)
            finally:
                conn.close()
        except Exception:
            pass
    
    def _save_user_preferences(self):
        """Save user preferences to database"""
        try:
            conn = sqlite3.connect(str(self.db_path))
            try:
                c = conn.cursor()
                
                for pref_name in vars(self.user_preferences):
                    pref_value = getattr(self.user_preferences, pref_name)
                    c.execute("""INSERT OR REPLACE INTO user_preferences 
                                (pref_name, pref_value, updated_at)
                                VALUES (?, ?, ?)""",
                             (pref_name, pref_value, time.time()))
                
                conn.commit()
            finally:
                conn.close()
        except Exception:
            pass
    
    def learn_user_preference(self, preference: str, value: float, positive: bool = True):
        """Learn user preference from feedback"""
        current = getattr(self.user_preferences, preference, 0.5)
        
        if positive:
            # User liked this style
            new_value = min(1.0, current + 0.1)
        else:
            # User didn't like this style
            new_value = max(0.0, current - 0.1)
        
        setattr(self.user_preferences, preference, new_value)
        self._save_user_preferences()
    
    def _apply_user_preferences(self, response: str) -> str:
        """Apply user preferences to response"""
        prefs = self.user_preferences
        
        # Formality
        if prefs.formality < 0.3:
            # Casual style
            response = response.replace('aap', 'tum')
            response = response.replace('AAP', 'TUM')
        
        # Enthusiasm
        if prefs.enthusiasm > 0.7:
            # Add excitement
            if not response.endswith('!'):
                response = response + '!'
        
        # Length
        if prefs.length < 0.3:
            # Short responses
            sentences = response.split('.')
            if len(sentences) > 2:
                response = '. '.join(sentences[:2]) + '.'
        
        # Emoji use
        if prefs.emoji_use > 0.5:
            # Add emoji occasionally
            import random
            if random.random() > 0.7:
                emojis = ['😊', '💫', '✨', '❤️']
                response = response + ' ' + random.choice(emojis)
        
        return response
    
    # =========================================================
    # TIER 6: REAL-TIME LEARNING
    # =========================================================
    
    def _log_learning_event(self, event_type: str, event_data: Dict, impact: float = 0.0):
        """Log a learning event"""
        try:
            conn = sqlite3.connect(str(self.db_path))
            try:
                c = conn.cursor()
                
                c.execute("""INSERT INTO learning_events 
                            (event_type, event_data, impact_score)
                            VALUES (?, ?, ?)""",
                         (event_type, json.dumps(event_data), impact))
                
                conn.commit()
            finally:
                conn.close()
        except Exception:
            pass
    
    def update_response_quality(self, user_input: str, response: str, 
                               positive: bool) -> bool:
        """Update response quality based on user feedback - REAL TIME"""
        try:
            conn = sqlite3.connect(str(self.db_path))
            try:
                c = conn.cursor()
                
                # Find the response
                c.execute("""SELECT id, quality_score, times_positive, times_negative
                            FROM enhanced_responses 
                            WHERE user_input = ? AND response = ?
                            ORDER BY created_at DESC LIMIT 1""", 
                         (user_input[:500], response[:1000]))
                
                row = c.fetchone()
                
                if row:
                    resp_id, current_quality, pos_count, neg_count = row
                    
                    if positive:
                        new_quality = min(1.0, current_quality + 0.1)
                        new_pos = pos_count + 1
                        new_neg = neg_count
                    else:
                        new_quality = max(0.0, current_quality - 0.15)
                        new_pos = pos_count
                        new_neg = neg_count + 1
                    
                    c.execute("""UPDATE enhanced_responses 
                                SET quality_score = ?, times_positive = ?, times_negative = ?
                                WHERE id = ?""",
                             (new_quality, new_pos, new_neg, resp_id))
                    
                    # Log learning event
                    self._log_learning_event('quality_update', {
                        'user_input': user_input[:100],
                        'response': response[:100],
                        'positive': positive,
                        'old_quality': current_quality,
                        'new_quality': new_quality
                    }, 0.1 if positive else -0.1)
                
                conn.commit()
            finally:
                conn.close()
            
            # Learn user preferences from feedback
            if positive:
                self.learn_user_preference('enthusiasm', 0.05, True)
            else:
                self.learn_user_preference('enthusiasm', 0.05, False)
            
            return True
            
        except Exception as e:
            print(f"Quality update error: {e}")
            return False
    
    def instant_learn(self, user_input: str, llm_response: str, 
                     emotion: str, context: Dict = None) -> bool:
        """Instant learning from every conversation - REAL TIME"""
        try:
            # 1. Store response with embedding
            self.store_enhanced_response(user_input, llm_response, emotion, context)
            
            # 2. Extract and store patterns
            patterns = self._extract_patterns_from_response(llm_response, emotion)
            for pattern in patterns:
                self._store_pattern(pattern)
            
            # 3. Update conversation context
            self.add_conversation_turn(user_input, llm_response, emotion)
            
            # 4. Log learning event
            self._log_learning_event('instant_learn', {
                'user_input': user_input[:100],
                'emotion': emotion,
                'patterns_found': len(patterns)
            }, 0.05)
            
            return True
            
        except Exception as e:
            print(f"Instant learn error: {e}")
            return False
    
    # =========================================================
    # MAIN API METHODS
    # =========================================================
    
    def store_enhanced_response(self, user_input: str, llm_response: str,
                               emotion: str, context: Dict = None, 
                               speech_text: str = None) -> bool:
        """Store response with all enhancements"""
        try:
            conn = sqlite3.connect(str(self.db_path))
            try:
                c = conn.cursor()
                
                # Extract features
                user_style = self._extract_user_style(user_input)
                response_type = self._classify_response_type(llm_response)
                
                # Get embedding (Tier 1)
                embedding = self._get_embedding(user_input)
                embedding_bytes = self._serialize_embedding(embedding) if embedding is not None else None
                
                # Store
                c.execute("""INSERT INTO enhanced_responses 
                            (user_input, response, speech_text, emotion, context,
                             user_style, response_type, embedding)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                         (user_input[:500], llm_response[:1000], speech_text, emotion,
                          json.dumps(context or {}), user_style, response_type, embedding_bytes))
                
                conn.commit()
            finally:
                conn.close()
            
            # Add to conversation history
            self.add_conversation_turn(user_input, llm_response, emotion)
            
            return True
            
        except Exception as e:
            print(f"Store error: {e}")
            return False
    
    def get_enhanced_response(self, user_input: str, emotion: str,
                             context: Dict = None) -> Optional[str]:
        """Get response using all 6 tiers"""
        if context is None:
            context = {'hour': time.localtime().tm_hour}
        
        # Tier 3: Analyze conversation flow
        flow_analysis = self._analyze_conversation_flow()
        
        # Get candidates using multiple strategies
        candidates = self._find_enhanced_candidates(user_input, emotion, context)
        
        if not candidates:
            # Tier 4: Try generating from patterns
            pattern_response = self._generate_from_patterns(emotion, context)
            if pattern_response:
                return self._apply_user_preferences(pattern_response)
            return None
        
        # Score candidates with all factors
        scored_candidates = self._score_candidates(candidates, emotion, context, flow_analysis)
        
        # Select best candidate
        best = self._select_best_candidate(scored_candidates)
        
        if not best:
            return None
        
        # Adapt the response
        adapted = self._adapt_enhanced_response(best, user_input, emotion, context, flow_analysis)
        
        # Tier 5: Apply user preferences
        adapted = self._apply_user_preferences(adapted)
        
        # Track for variety
        self.recent_responses.append(adapted[:100])
        
        return adapted
    
    def _find_enhanced_candidates(self, user_input: str, emotion: str,
                                 context: Dict) -> List[Dict]:
        """Find candidates using multiple strategies"""
        candidates = []
        
        try:
            conn = sqlite3.connect(str(self.db_path))
            try:
                c = conn.cursor()
                
                # Strategy 1: Semantic similarity (Tier 1)
                query_embedding = self._get_embedding(user_input)
                if query_embedding is not None:
                    c.execute("""SELECT id, user_input, response, emotion, context,
                                user_style, response_type, quality_score, embedding
                                FROM enhanced_responses 
                                ORDER BY created_at DESC
                                LIMIT 100""")
                    
                    for row in c.fetchall():
                        stored_embedding = self._deserialize_embedding(row[8])
                        if stored_embedding is not None:
                            similarity = self._compute_cosine_similarity(query_embedding, stored_embedding)
                            if similarity > 0.3:
                                candidates.append({
                                    'id': row[0],
                                    'user_input': row[1],
                                    'response': row[2],
                                    'emotion': row[3],
                                    'context': row[4],
                                    'user_style': row[5],
                                    'response_type': row[6],
                                    'quality': row[7],
                                    'semantic_similarity': similarity,
                                    'source': 'semantic'
                                })
                
                # Strategy 2: Keyword similarity (fallback)
                if len(candidates) < 3:
                    c.execute("""SELECT id, user_input, response, emotion, context,
                                user_style, response_type, quality_score
                                FROM enhanced_responses 
                                ORDER BY quality_score DESC, times_used DESC
                                LIMIT 50""")
                    
                    for row in c.fetchall():
                        keyword_sim = self._keyword_similarity(user_input, row[1])
                        if keyword_sim > 0.2:
                            candidates.append({
                                'id': row[0],
                                'user_input': row[1],
                                'response': row[2],
                                'emotion': row[3],
                                'context': row[4],
                                'user_style': row[5],
                                'response_type': row[6],
                                'quality': row[7],
                                'semantic_similarity': keyword_sim,
                                'source': 'keyword'
                            })
            finally:
                conn.close()
            
        except Exception as e:
            print(f"Find candidates error: {e}")
        
        # Remove duplicates
        seen = set()
        unique = []
        for c in candidates:
            if c['id'] not in seen:
                seen.add(c['id'])
                unique.append(c)
        
        return unique
    
    def _keyword_similarity(self, text1: str, text2: str) -> float:
        """Calculate keyword-based similarity"""
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())
        
        if not words1 or not words2:
            return 0.0
        
        intersection = words1 & words2
        union = words1 | words2
        
        return len(intersection) / len(union) if union else 0.0
    
    def _score_candidates(self, candidates: List[Dict], emotion: str,
                         context: Dict, flow_analysis: Dict) -> List[Dict]:
        """Score candidates with multiple factors"""
        scored = []
        
        for candidate in candidates:
            score = 0.0
            
            # Semantic similarity score (Tier 1)
            score += candidate.get('semantic_similarity', 0.5) * 0.35
            
            # Emotion match score (Tier 2)
            emotion_match = self._calculate_emotion_match(candidate['emotion'], emotion)
            score += emotion_match * 0.25
            
            # Context match score (Tier 2)
            context_match = self._calculate_context_match(candidate.get('context', ''), context)
            score += context_match * 0.15
            
            # Quality score
            score += candidate['quality'] * 0.15
            
            # Conversation context bonus (Tier 3)
            if flow_analysis['is_continuation'] and candidate['response_type'] == 'continuation':
                score += 0.1
            
            if flow_analysis['needs_comfort'] and candidate['response_type'] in ['care', 'comfort']:
                score += 0.1
            
            if flow_analysis['needs_enthusiasm'] and candidate['response_type'] in ['encouragement', 'playful']:
                score += 0.1
            
            # Variety penalty
            response_preview = candidate['response'][:100]
            if response_preview in self.recent_responses:
                score *= 0.3
            
            scored.append({**candidate, 'final_score': score})
        
        return scored
    
    def _select_best_candidate(self, scored_candidates: List[Dict]) -> Optional[Dict]:
        """Select best candidate with weighted random"""
        if not scored_candidates:
            return None
        
        # Sort by score
        scored_candidates.sort(key=lambda x: x['final_score'], reverse=True)
        
        # Take top 3
        top = scored_candidates[:min(3, len(scored_candidates))]
        
        # Weighted random selection
        weights = [c['final_score'] for c in top]
        total = sum(weights)
        
        if total > 0:
            probs = [w/total for w in weights]
            idx = np.random.choice(len(top), p=probs)
            return top[idx]
        
        return top[0]
    
    def _adapt_enhanced_response(self, candidate: Dict, user_input: str,
                                emotion: str, context: Dict, 
                                flow_analysis: Dict) -> str:
        """Adapt response with all enhancements"""
        response = candidate['response']
        
        # User style adaptation
        user_style = self._extract_user_style(user_input)
        if user_style == 'roman_urdu':
            response = self._adapt_to_roman_urdu(response)
        
        # Emotion intensity
        intensity = self._get_emotion_intensity(user_input)
        if intensity > 0.8:
            response = self._add_enthusiasm(response)
        elif intensity < 0.3:
            response = self._soften_response(response)
        
        # Time context
        if 'hour' in context:
            response = self._add_time_context(response, context['hour'])
        
        # Conversation flow adaptation (Tier 3)
        if flow_analysis['is_greeting']:
            response = self._add_greeting_touch(response)
        
        if flow_analysis['needs_comfort']:
            response = self._add_comfort_touch(response)
        
        # Variety
        response = self._ensure_variety(response)
        
        return response
    
    # =========================================================
    # HELPER METHODS
    # =========================================================
    
    def _extract_user_style(self, text: str) -> str:
        """Extract user's language style"""
        text_lower = text.lower()
        
        urdu_patterns = ['kya', 'kaise', 'kahan', 'kyun', 'hai', 'ho', 'hoon']
        urdu_count = sum(1 for p in urdu_patterns if p in text_lower)
        
        english_patterns = ['what', 'how', 'where', 'why', 'is', 'are']
        english_count = sum(1 for p in english_patterns if p in text_lower)
        
        if urdu_count > english_count:
            return 'roman_urdu'
        elif english_count > urdu_count:
            return 'english'
        return 'mixed'
    
    def _classify_response_type(self, response: str) -> str:
        """Classify response type"""
        response_lower = response.lower()
        
        if any(w in response_lower for w in ['hello', 'hi', 'hey', 'salam']):
            return 'greeting'
        if any(w in response_lower for w in ['fikar', 'khayal', 'break', 'rest']):
            return 'care'
        if any(w in response_lower for w in ['best', 'proud', 'awesome']):
            return 'encouragement'
        if any(w in response_lower for w in ['hoon na', 'sath', 'support']):
            return 'comfort'
        if any(w in response_lower for w in ['hehe', 'haha', 'maza']):
            return 'playful'
        return 'general'
    
    def _adapt_to_roman_urdu(self, response: str) -> str:
        """Adapt to Roman Urdu"""
        adaptations = {'Hello': 'Hi', 'Good morning': 'Subah bakhair'}
        for eng, urdu in adaptations.items():
            response = response.replace(eng, urdu)
        return response
    
    def _get_emotion_intensity(self, text: str) -> float:
        """Get emotion intensity"""
        exclamation_count = text.count('!')
        caps_ratio = sum(1 for c in text if c.isupper()) / max(len(text), 1)
        return min(1.0, 0.5 + exclamation_count * 0.1 + caps_ratio * 0.3)
    
    def _add_enthusiasm(self, response: str) -> str:
        """Add enthusiasm"""
        if not response.endswith('!'):
            response = response + '!'
        return response
    
    def _soften_response(self, response: str) -> str:
        """Soften response"""
        response = response.rstrip('!')
        if not response.endswith('.'):
            response = response + '.'
        return response
    
    def _add_time_context(self, response: str, hour: int) -> str:
        """Add time context"""
        if np.random.random() > 0.8:
            if 5 <= hour < 12:
                return f"Subah bakhair! {response}"
            elif 17 <= hour < 21:
                return f"Shaam mubarak! {response}"
        return response
    
    def _add_greeting_touch(self, response: str) -> str:
        """Add greeting touch"""
        return response
    
    def _add_comfort_touch(self, response: str) -> str:
        """Add comfort touch"""
        return response
    
    def _ensure_variety(self, response: str) -> str:
        """Ensure variety"""
        if response[:100] in self.recent_responses:
            variations = [' ', '...', ' 😊']
            response = response + np.random.choice(variations)
        return response
    
    def get_stats(self) -> Dict:
        """Get engine statistics"""
        try:
            conn = sqlite3.connect(str(self.db_path))
            try:
                c = conn.cursor()
                
                stats = {}
                
                c.execute("SELECT COUNT(*) FROM enhanced_responses")
                stats["total_responses"] = c.fetchone()[0]
                
                c.execute("SELECT COUNT(*) FROM conversation_turns")
                stats["conversation_turns"] = c.fetchone()[0]
                
                c.execute("SELECT COUNT(*) FROM response_templates")
                stats["templates"] = c.fetchone()[0]
                
                c.execute("SELECT COUNT(*) FROM learning_events")
                stats["learning_events"] = c.fetchone()[0]
                
                c.execute("SELECT AVG(quality_score) FROM enhanced_responses")
                row = c.fetchone()
                stats["avg_quality"] = round(row[0], 3) if row[0] else 0
            finally:
                conn.close()
            
            # Add user preferences
            stats["user_preferences"] = {
                'formality': self.user_preferences.formality,
                'enthusiasm': self.user_preferences.enthusiasm,
                'length': self.user_preferences.length,
                'emoji_use': self.user_preferences.emoji_use
            }
            
            return stats
            
        except Exception:
            return {}


# Global instance
enhanced_engine = EnhancedAdaptiveEngine()
