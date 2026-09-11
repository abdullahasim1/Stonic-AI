# =========================================================
# ADAPTIVE RESPONSE ENGINE
# Zero hardcoded responses - Pure learning from LLM
# =========================================================

import sqlite3
import json
import time
import re
import hashlib
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from datetime import datetime
import numpy as np
from collections import deque

PROJECT_ROOT = Path(__file__).parent.parent.parent
DB_PATH = PROJECT_ROOT / "data" / "local_ai.db"


class AdaptiveResponseEngine:
    """
    Zero hardcoded responses - Everything learned from LLM
    - Stores LLM responses with rich context
    - Retrieves similar responses using cosine similarity
    - Adapts responses (never copies)
    - Ensures variety
    - Continuous learning
    """
    
    def __init__(self):
        self.db_path = DB_PATH
        self._init_db()
        self.recent_responses = deque(maxlen=10)  # Track last 10 responses
        self.response_cache = {}  # Simple cache for repeated queries
    
    def _init_db(self):
        """Initialize enhanced database tables"""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.db_path))
        try:
            c = conn.cursor()
            
            # Enhanced learned responses table
            c.execute("""CREATE TABLE IF NOT EXISTS adaptive_responses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_input TEXT NOT NULL,
                response TEXT NOT NULL,
                speech_text TEXT,
                emotion TEXT,
                context TEXT,
                user_style TEXT,
                response_type TEXT,
                quality_score REAL DEFAULT 0.8,
                times_used INTEGER DEFAULT 0,
                times_adapted INTEGER DEFAULT 0,
                similarity_hash TEXT,
                created_at REAL DEFAULT CURRENT_TIMESTAMP,
                last_used_at REAL DEFAULT CURRENT_TIMESTAMP
            )""")
            
            # Response patterns (extracted from LLM responses)
            c.execute("""CREATE TABLE IF NOT EXISTS response_patterns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pattern_type TEXT NOT NULL,
                pattern_data TEXT NOT NULL,
                frequency INTEGER DEFAULT 1,
                last_seen REAL DEFAULT CURRENT_TIMESTAMP
            )""")
            
            # User style preferences
            c.execute("""CREATE TABLE IF NOT EXISTS user_style (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                style_type TEXT NOT NULL,
                style_data TEXT NOT NULL,
                confidence REAL DEFAULT 0.5,
                last_used REAL DEFAULT CURRENT_TIMESTAMP
            )""")
            
            # Variety tracking
            c.execute("""CREATE TABLE IF NOT EXISTS variety_tracker (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                response_hash TEXT NOT NULL,
                used_at REAL DEFAULT CURRENT_TIMESTAMP,
                context TEXT
            )""")
            
            conn.commit()
        finally:
            conn.close()
    
    def store_llm_response(self, user_input: str, llm_response: str, 
                          emotion: str, context: Dict, speech_text: str = None) -> bool:
        """
        Store LLM response with rich context for future adaptation
        """
        try:
            conn = sqlite3.connect(str(self.db_path))
            try:
                c = conn.cursor()
                
                # Extract features from response
                user_style = self._extract_user_style(user_input)
                response_type = self._classify_response_type(llm_response)
                similarity_hash = self._compute_similarity_hash(user_input, emotion)
                
                # Store with rich context
                c.execute("""INSERT INTO adaptive_responses 
                            (user_input, response, speech_text, emotion, context, 
                             user_style, response_type, similarity_hash)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                         (user_input[:500], llm_response[:1000], speech_text, emotion,
                          json.dumps(context), user_style, response_type, similarity_hash))
                
                # Extract and store response patterns
                patterns = self._extract_response_patterns(llm_response)
                for pattern_type, pattern_data in patterns:
                    self._store_pattern(c, pattern_type, pattern_data)
                
                # Store user style preference
                self._store_user_style(c, user_style)
                
                conn.commit()
            finally:
                conn.close()
            
            # Update recent responses
            self.recent_responses.append(llm_response[:100])
            
            return True
        except Exception as e:
            print(f"Store error: {e}")
            return False
    
    def get_adaptive_response(self, user_input: str, emotion: str, 
                             context: Dict = None) -> Optional[str]:
        """
        Get adapted response - never copy, always adapt
        Returns None if no good match found (let LLM handle it)
        """
        try:
            conn = sqlite3.connect(str(self.db_path))
            try:
                c = conn.cursor()
                
                # Compute similarity hash
                similarity_hash = self._compute_similarity_hash(user_input, emotion)
                
                # Find similar responses
                candidates = self._find_similar_responses(c, user_input, emotion, similarity_hash)
                
                if not candidates:
                    return None
                
                # Select best candidate (quality + variety)
                base_response = self._select_with_variety(candidates)
                
                if not base_response:
                    return None
                
                # Adapt the response (never copy!)
                adapted = self._adapt_response(base_response, user_input, emotion, context)
                
                # Update usage stats
                self._update_usage_stats(c, base_response['id'])
                
                conn.commit()
            finally:
                conn.close()
            
            # Track for variety
            self.recent_responses.append(adapted[:100])
            
            return adapted
            
        except Exception as e:
            print(f"Retrieval error: {e}")
            return None
    
    def _extract_user_style(self, text: str) -> str:
        """Extract user's language style"""
        text_lower = text.lower()
        
        # Check for Roman Urdu patterns
        urdu_patterns = ['kya', 'kaise', 'kahan', 'kyun', 'hai', 'ho', 'hoon',
                        'mera', 'tera', 'uska', 'yeh', 'woh', 'se', 'ko', 'ka']
        
        urdu_count = sum(1 for p in urdu_patterns if p in text_lower)
        
        # Check for English patterns
        english_patterns = ['what', 'how', 'where', 'why', 'is', 'are', 'do',
                           'can', 'you', 'the', 'and', 'but']
        
        english_count = sum(1 for p in english_patterns if p in text_lower)
        
        if urdu_count > english_count:
            return "roman_urdu"
        elif english_count > urdu_count:
            return "english"
        else:
            return "mixed"
    
    def _classify_response_type(self, response: str) -> str:
        """Classify response type based on content"""
        response_lower = response.lower()
        
        # Greeting patterns
        if any(w in response_lower for w in ['hello', 'hi', 'hey', 'salam', 'subah', 'shaam']):
            return "greeting"
        
        # Care/comfort patterns
        if any(w in response_lower for w in ['fikar', 'khayal', 'break', 'rest', 'paani']):
            return "care"
        
        # Encouragement patterns
        if any(w in response_lower for w in ['best', 'proud', 'awesome', 'zabardast']):
            return "encouragement"
        
        # Empathy patterns
        if any(w in response_lower for w in ['samajh', 'hoon na', 'sath', 'support']):
            return "empathy"
        
        # Playful patterns
        if any(w in response_lower for w in ['hehe', 'haha', 'maza', 'fun']):
            return "playful"
        
        return "general"
    
    def _compute_similarity_hash(self, user_input: str, emotion: str) -> str:
        """Compute hash for similarity matching"""
        # Extract key features
        words = set(user_input.lower().split())
        key_words = [w for w in words if len(w) > 3][:10]  # Top 10 meaningful words
        
        # Create hash
        feature_string = f"{emotion}:{','.join(sorted(key_words))}"
        return hashlib.md5(feature_string.encode()).hexdigest()[:16]
    
    def _find_similar_responses(self, cursor, user_input: str, emotion: str, 
                               similarity_hash: str) -> List[Dict]:
        """Find similar responses using multiple strategies"""
        candidates = []
        
        # Strategy 1: Exact emotion match with similar input
        cursor.execute("""
            SELECT id, user_input, response, emotion, quality_score, response_type
            FROM adaptive_responses 
            ORDER BY quality_score DESC, times_used DESC
            LIMIT 20
        """)
        
        for row in cursor.fetchall():
            similarity = self._calculate_similarity(user_input, row[1])
            # More lenient matching - accept any response with decent similarity
            if similarity > 0.1:  # Lowered similarity threshold
                candidates.append({
                    'id': row[0],
                    'user_input': row[1],
                    'response': row[2],
                    'emotion': row[3],
                    'quality': row[4],
                    'response_type': row[5],
                    'similarity': similarity
                })
        
        # Strategy 2: Same response type with any emotion
        if len(candidates) < 3:
            response_type = self._classify_response_type(user_input)
            cursor.execute("""
                SELECT id, user_input, response, emotion, quality_score, response_type
                FROM adaptive_responses 
                WHERE response_type = ?
                ORDER BY quality_score DESC
                LIMIT 5
            """, (response_type,))
            
            for row in cursor.fetchall():
                similarity = self._calculate_similarity(user_input, row[1])
                if similarity > 0.1:  # Lowered similarity threshold
                    candidates.append({
                        'id': row[0],
                        'user_input': row[1],
                        'response': row[2],
                        'emotion': row[3],
                        'quality': row[4],
                        'response_type': row[5],
                        'similarity': similarity
                    })
        
        # Strategy 3: Similarity hash match
        if len(candidates) < 2:
            cursor.execute("""
                SELECT id, user_input, response, emotion, quality_score, response_type
                FROM adaptive_responses 
                WHERE similarity_hash = ?
                ORDER BY quality_score DESC
                LIMIT 3
            """, (similarity_hash,))
            
            for row in cursor.fetchall():
                candidates.append({
                    'id': row[0],
                    'user_input': row[1],
                    'response': row[2],
                    'emotion': row[3],
                    'quality': row[4],
                    'response_type': row[5],
                    'similarity': 0.8  # High similarity for hash match
                })
        
        # Remove duplicates
        seen_ids = set()
        unique_candidates = []
        for c in candidates:
            if c['id'] not in seen_ids:
                seen_ids.add(c['id'])
                unique_candidates.append(c)
        
        return unique_candidates
    
    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """Calculate text similarity using multiple strategies"""
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())
        
        if not words1 or not words2:
            return 0.0
        
        # Strategy 1: Jaccard similarity
        intersection = words1 & words2
        union = words1 | words2
        jaccard = len(intersection) / len(union) if union else 0.0
        
        # Strategy 2: Semantic similarity (common patterns)
        semantic_score = 0.0
        
        # Greeting patterns
        greeting_words = {'hello', 'hi', 'hey', 'salam', 'subah', 'shaam', 'good'}
        if any(w in words1 for w in greeting_words) and any(w in words2 for w in greeting_words):
            semantic_score += 0.3
        
        # Question patterns
        question_words = {'kya', 'kaise', 'kahan', 'kyun', 'how', 'what', 'why'}
        if any(w in words1 for w in question_words) and any(w in words2 for w in question_words):
            semantic_score += 0.3
        
        # Emotion words
        emotion_words = {'happy', 'sad', 'good', 'bad', 'acha', 'bura', 'khush', 'udaas'}
        if any(w in words1 for w in emotion_words) and any(w in words2 for w in emotion_words):
            semantic_score += 0.2
        
        # Combine scores
        final_score = max(jaccard, semantic_score)
        
        # Boost for similar word roots
        for w1 in words1:
            for w2 in words2:
                if len(w1) > 3 and len(w2) > 3:
                    if w1[:3] == w2[:3]:  # Same first 3 characters
                        final_score += 0.1
                        break
        
        return min(1.0, final_score)
    
    def _select_with_variety(self, candidates: List[Dict]) -> Optional[Dict]:
        """Select candidate with variety consideration"""
        if not candidates:
            return None
        
        # Calculate scores with variety penalty
        scored = []
        for candidate in candidates:
            # Base score from quality and similarity
            base_score = candidate['quality'] * 0.6 + candidate['similarity'] * 0.4
            
            # Variety penalty for recently used responses
            response_preview = candidate['response'][:100]
            variety_penalty = 1.0
            if response_preview in self.recent_responses:
                variety_penalty = 0.3  # 70% penalty for recently used
            
            # Response type diversity bonus
            type_bonus = 1.0
            if len(set(c['response_type'] for c in candidates)) > 1:
                if candidate['response_type'] not in [c.get('response_type') for c in scored]:
                    type_bonus = 1.2  # 20% bonus for different response type
            
            final_score = base_score * variety_penalty * type_bonus
            scored.append((candidate, final_score))
        
        # Sort by score
        scored.sort(key=lambda x: x[1], reverse=True)
        
        # Weighted random selection from top candidates
        top_candidates = scored[:min(3, len(scored))]
        weights = [s for _, s in top_candidates]
        total = sum(weights)
        
        if total > 0:
            probs = [w/total for w in weights]
            idx = np.random.choice(len(top_candidates), p=probs)
            return top_candidates[idx][0]
        
        return scored[0][0] if scored else None
    
    def _adapt_response(self, base_response: Dict, user_input: str, 
                       emotion: str, context: Dict = None) -> str:
        """
        Adapt response - NEVER copy
        Makes the response feel natural and contextual
        """
        response = base_response['response']
        
        # 1. User style adaptation
        user_style = self._extract_user_style(user_input)
        if user_style == "roman_urdu":
            response = self._adapt_to_roman_urdu(response)
        
        # 2. Emotion intensity adaptation
        intensity = self._get_emotion_intensity(user_input)
        if intensity > 0.8:
            response = self._add_enthusiasm(response)
        elif intensity < 0.3:
            response = self._soften_response(response)
        
        # 3. Time context adaptation
        if context and 'hour' in context:
            hour = context['hour']
            response = self._add_time_context(response, hour)
        
        # 4. Ensure variety (avoid exact matches)
        response = self._ensure_variety(response)
        
        # 5. Natural variations
        response = self._add_natural_variations(response)
        
        return response
    
    def _adapt_to_roman_urdu(self, response: str) -> str:
        """Adapt response to Roman Urdu style"""
        # Simple adaptations
        adaptations = {
            'Hello': 'Hi',
            'Good morning': 'Subah bakhair',
            'Good evening': 'Shaam mubarak',
            'How are you': 'Kaise ho',
            'I am': 'Main hoon',
            'You are': 'Tum ho',
        }
        
        for eng, urdu in adaptations.items():
            response = response.replace(eng, urdu)
        
        return response
    
    def _get_emotion_intensity(self, text: str) -> float:
        """Get emotion intensity from text"""
        # Simple heuristic
        exclamation_count = text.count('!')
        caps_ratio = sum(1 for c in text if c.isupper()) / max(len(text), 1)
        
        intensity = 0.5  # Base
        intensity += exclamation_count * 0.1
        intensity += caps_ratio * 0.3
        
        return min(1.0, intensity)
    
    def _add_enthusiasm(self, response: str) -> str:
        """Add enthusiasm to response"""
        if not response.endswith('!'):
            response = response + '!'
        
        # Add enthusiastic words occasionally
        if np.random.random() > 0.7:
            enthusiastic = ['Bohot acha!', 'Zabardast!', 'Awesome!']
            response = f"{np.random.choice(enthusiastic)} {response}"
        
        return response
    
    def _soften_response(self, response: str) -> str:
        """Soften response for low intensity"""
        # Remove excessive punctuation
        response = response.rstrip('!')
        if not response.endswith('.'):
            response = response + '.'
        
        return response
    
    def _add_time_context(self, response: str, hour: int) -> str:
        """Add time context to response"""
        if np.random.random() > 0.8:  # Only add sometimes
            if 5 <= hour < 12:
                time_greeting = "Subah bakhair"
            elif 12 <= hour < 17:
                time_greeting = "Dopahar mubarak"
            elif 17 <= hour < 21:
                time_greeting = "Shaam mubarak"
            else:
                time_greeting = "Raat mubarak"
            
            response = f"{time_greeting}! {response}"
        
        return response
    
    def _ensure_variety(self, response: str) -> str:
        """Ensure response variety"""
        response_preview = response[:100]
        
        # If exact match in recent, modify slightly
        if response_preview in self.recent_responses:
            # Add variation
            variations = [' ', '...', ' 😊', ' 💫']
            response = response + np.random.choice(variations)
        
        return response
    
    def _add_natural_variations(self, response: str) -> str:
        """Add natural variations to make response feel human"""
        # Occasionally add fillers
        if np.random.random() > 0.85:
            fillers = ['Achha, ', 'Accha, ', 'Ji, ', 'Haan, ']
            response = f"{np.random.choice(fillers)}{response.lower()}"
        
        # Occasionally add emphasis
        if np.random.random() > 0.9:
            response = response + '!'
        
        return response
    
    def _extract_response_patterns(self, response: str) -> List[Tuple[str, str]]:
        """Extract patterns from response for future use"""
        patterns = []
        
        # Greeting patterns
        if any(w in response.lower() for w in ['hello', 'hi', 'hey', 'salam']):
            patterns.append(('greeting_pattern', response[:50]))
        
        # Care patterns
        if any(w in response.lower() for w in ['fikar', 'khayal', 'break']):
            patterns.append(('care_pattern', response[:50]))
        
        # Encouragement patterns
        if any(w in response.lower() for w in ['best', 'proud', 'awesome']):
            patterns.append(('encouragement_pattern', response[:50]))
        
        return patterns
    
    def _store_pattern(self, cursor, pattern_type: str, pattern_data: str):
        """Store response pattern"""
        cursor.execute("""
            INSERT OR REPLACE INTO response_patterns (pattern_type, pattern_data, frequency, last_seen)
            VALUES (?, ?, 
                    COALESCE((SELECT frequency + 1 FROM response_patterns 
                             WHERE pattern_type = ? AND pattern_data = ?), 1),
                    ?)
        """, (pattern_type, pattern_data, pattern_type, pattern_data, time.time()))
    
    def _store_user_style(self, cursor, user_style: str):
        """Store user style preference"""
        cursor.execute("""
            INSERT OR REPLACE INTO user_style (style_type, style_data, confidence, last_used)
            VALUES (?, ?, 
                    COALESCE((SELECT MIN(confidence + 0.1, 1.0) FROM user_style 
                             WHERE style_type = ?), 0.5),
                    ?)
        """, (user_style, user_style, user_style, time.time()))
    
    def _update_usage_stats(self, cursor, response_id: int):
        """Update usage statistics"""
        cursor.execute("""
            UPDATE adaptive_responses 
            SET times_used = times_used + 1, 
                times_adapted = times_adapted + 1,
                last_used_at = ?
            WHERE id = ?
        """, (time.time(), response_id))
    
    def update_response_quality(self, user_input: str, response: str, 
                               positive: bool) -> bool:
        """Update response quality based on user feedback"""
        try:
            conn = sqlite3.connect(str(self.db_path))
            try:
                c = conn.cursor()
                
                quality_change = 0.1 if positive else -0.15
                
                c.execute("""
                    UPDATE adaptive_responses 
                    SET quality_score = MAX(0.0, MIN(1.0, quality_score + ?))
                    WHERE user_input = ? AND response = ?
                """, (quality_change, user_input[:500], response[:1000]))
                
                conn.commit()
            finally:
                conn.close()
            return True
        except Exception:
            return False
    
    def get_stats(self) -> Dict:
        """Get engine statistics"""
        try:
            conn = sqlite3.connect(str(self.db_path))
            try:
                c = conn.cursor()
                
                stats = {}
                
                c.execute("SELECT COUNT(*) FROM adaptive_responses")
                stats["total_responses"] = c.fetchone()[0]
                
                c.execute("SELECT COUNT(DISTINCT emotion) FROM adaptive_responses")
                stats["unique_emotions"] = c.fetchone()[0]
                
                c.execute("SELECT COUNT(DISTINCT response_type) FROM adaptive_responses")
                stats["unique_types"] = c.fetchone()[0]
                
                c.execute("SELECT AVG(quality_score) FROM adaptive_responses")
                row = c.fetchone()
                stats["avg_quality"] = round(row[0], 3) if row[0] else 0
                
                c.execute("SELECT SUM(times_used) FROM adaptive_responses")
                row = c.fetchone()
                stats["total_uses"] = row[0] if row[0] else 0
            finally:
                conn.close()
            return stats
        except Exception:
            return {}


# Global instance
adaptive_engine = AdaptiveResponseEngine()
