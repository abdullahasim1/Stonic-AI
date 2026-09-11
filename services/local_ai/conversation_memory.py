# =========================================================
# CONVERSATION MEMORY - Learning & Pattern Recognition
# Remembers everything, learns patterns, adapts
# =========================================================

import sqlite3
import json
import time
import hashlib
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import numpy as np

PROJECT_ROOT = Path(__file__).parent.parent.parent
DB_PATH = PROJECT_ROOT / "data" / "local_ai.db"


class ConversationMemory:
    """Learns from every conversation, remembers patterns, adapts to user"""
    
    def __init__(self):
        self.db_path = DB_PATH
        self._init_db()
    
    def _init_db(self):
        """Initialize database tables"""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.db_path))
        try:
            c = conn.cursor()
            
            # Conversation history with embeddings
            c.execute("""CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                emotion TEXT,
                topic TEXT,
                intent TEXT,
                timestamp REAL DEFAULT CURRENT_TIMESTAMP,
                session_id TEXT,
                response_quality REAL,
                user_feedback TEXT
            )""")
            
            # User patterns & preferences
            c.execute("""CREATE TABLE IF NOT EXISTS user_patterns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pattern_type TEXT NOT NULL,
                pattern_data TEXT NOT NULL,
                confidence REAL DEFAULT 0.5,
                occurrences INTEGER DEFAULT 1,
                last_seen REAL DEFAULT CURRENT_TIMESTAMP
            )""")
            
            # Learned responses (what worked well)
            c.execute("""CREATE TABLE IF NOT EXISTS learned_responses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                context TEXT NOT NULL,
                response TEXT NOT NULL,
                emotion TEXT,
                quality_score REAL DEFAULT 0.5,
                times_used INTEGER DEFAULT 0,
                times_positive INTEGER DEFAULT 0,
                created_at REAL DEFAULT CURRENT_TIMESTAMP
            )""")
            
            # User personality profile
            c.execute("""CREATE TABLE IF NOT EXISTS user_profile (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                trait TEXT UNIQUE NOT NULL,
                value REAL DEFAULT 0.5,
                confidence REAL DEFAULT 0.5,
                updated_at REAL DEFAULT CURRENT_TIMESTAMP
            )""")
            
            # Memory snapshots (compressed long-term memory)
            c.execute("""CREATE TABLE IF NOT EXISTS memory_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                snapshot_date TEXT NOT NULL,
                summary TEXT NOT NULL,
                key_facts TEXT,
                emotional_state TEXT,
                topics_discussed TEXT
            )""")
            
            # Topic knowledge
            c.execute("""CREATE TABLE IF NOT EXISTS topic_knowledge (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                topic TEXT NOT NULL,
                knowledge TEXT NOT NULL,
                source TEXT,
                confidence REAL DEFAULT 0.5,
                last_reinforced REAL DEFAULT CURRENT_TIMESTAMP
            )""")
            
            conn.commit()
        finally:
            conn.close()
    
    def save_conversation(self, role: str, content: str, emotion: str = "neutral", 
                         topic: str = "", intent: str = "", session_id: str = "default") -> bool:
        """Save conversation to memory"""
        try:
            conn = sqlite3.connect(str(self.db_path))
            try:
                c = conn.cursor()
                c.execute("""INSERT INTO conversations (role, content, emotion, topic, intent, timestamp, session_id) 
                            VALUES (?, ?, ?, ?, ?, ?, ?)""",
                         (role, content, emotion, topic, intent, time.time(), session_id))
                conn.commit()
            finally:
                conn.close()
            
            # Analyze patterns from this message
            if role == "user":
                self._analyze_user_pattern(content, emotion, topic)
            
            return True
        except Exception:
            return False
    
    def _analyze_user_pattern(self, text: str, emotion: str, topic: str):
        """Analyze and store user patterns"""
        conn = sqlite3.connect(str(self.db_path))
        try:
            c = conn.cursor()
            
            # Time pattern (when user is active)
            hour = datetime.now().hour
            self._update_pattern(c, "active_hours", str(hour))
            
            # Language patterns
            words = text.lower().split()
            for word in words:
                if len(word) > 3:  # Only meaningful words
                    self._update_pattern(c, "vocabulary", word)
            
            # Greeting patterns
            if any(w in text.lower() for w in ["hello", "hi", "hey", "salam", "suno"]):
                self._update_pattern(c, "greeting_style", text[:50])
            
            # Question patterns
            if "?" in text or any(w in text.lower() for w in ["kya", "kaise", "kahan", "kyun", "how", "what", "why"]):
                self._update_pattern(c, "question_style", text[:50])
            
            # Emotional expression
            if emotion != "neutral":
                self._update_pattern(c, "emotional_expression", emotion)
            
            # Topic interest
            if topic:
                self._update_pattern(c, "topic_interest", topic)
            
            conn.commit()
        finally:
            conn.close()
    
    def _update_pattern(self, cursor, pattern_type: str, pattern_data: str):
        """Update or create pattern"""
        cursor.execute("SELECT id, occurrences FROM user_patterns WHERE pattern_type = ? AND pattern_data = ?",
                      (pattern_type, pattern_data))
        row = cursor.fetchone()
        
        if row:
            cursor.execute("UPDATE user_patterns SET occurrences = ?, last_seen = ? WHERE id = ?",
                          (row[1] + 1, time.time(), row[0]))
        else:
            cursor.execute("INSERT INTO user_patterns (pattern_type, pattern_data) VALUES (?, ?)",
                          (pattern_type, pattern_data))
    
    def learn_response(self, context: str, response: str, emotion: str, quality: float = 0.5):
        """Learn that this response worked well"""
        try:
            conn = sqlite3.connect(str(self.db_path))
            try:
                c = conn.cursor()
                
                # Check if similar response exists
                c.execute("SELECT id, quality_score FROM learned_responses WHERE context = ? LIMIT 1", (context,))
                row = c.fetchone()
                
                if row:
                    # Update with weighted average
                    new_quality = (row[1] * 0.7) + (quality * 0.3)
                    c.execute("UPDATE learned_responses SET quality_score = ?, times_used = times_used + 1 WHERE id = ?",
                             (new_quality, row[0]))
                else:
                    c.execute("""INSERT INTO learned_responses (context, response, emotion, quality_score) 
                                VALUES (?, ?, ?, ?)""", (context, response, emotion, quality))
                
                conn.commit()
            finally:
                conn.close()
            return True
        except Exception:
            return False
    
    def get_best_response(self, context: str, emotion: str = "neutral") -> Optional[str]:
        """Get the best learned response for this context"""
        try:
            conn = sqlite3.connect(str(self.db_path))
            try:
                c = conn.cursor()
                
                c.execute("""SELECT response, quality_score FROM learned_responses 
                            WHERE emotion = ? ORDER BY quality_score DESC LIMIT 5""", (emotion,))
                candidates = c.fetchall()
                
                if not candidates:
                    c.execute("""SELECT response, quality_score FROM learned_responses 
                                ORDER BY quality_score DESC LIMIT 5""")
                    candidates = c.fetchall()
            finally:
                conn.close()
            
            if candidates:
                # Weighted random selection based on quality
                weights = [q for _, q in candidates]
                total = sum(weights)
                if total > 0:
                    probs = [w/total for w in weights]
                    idx = np.random.choice(len(candidates), p=probs)
                    return candidates[idx][0]
            
            return None
        except Exception:
            return None
    
    def update_feedback(self, context: str, response: str, positive: bool):
        """Update response quality based on user feedback"""
        try:
            conn = sqlite3.connect(str(self.db_path))
            try:
                c = conn.cursor()
                
                if positive:
                    c.execute("""UPDATE learned_responses 
                                SET times_positive = times_positive + 1,
                                    quality_score = MIN(1.0, quality_score + 0.1)
                                WHERE context = ? AND response = ?""",
                             (context, response))
                else:
                    c.execute("""UPDATE learned_responses 
                                SET quality_score = MAX(0.0, quality_score - 0.15)
                                WHERE context = ? AND response = ?""",
                             (context, response))
                
                conn.commit()
            finally:
                conn.close()
            return True
        except Exception:
            return False
    
    def get_user_profile(self) -> Dict:
        """Get comprehensive user profile"""
        try:
            conn = sqlite3.connect(str(self.db_path))
            try:
                c = conn.cursor()
                
                profile = {}
                
                # Get top patterns
                c.execute("""SELECT pattern_type, pattern_data, occurrences 
                            FROM user_patterns ORDER BY occurrences DESC LIMIT 100""")
                for row in c.fetchall():
                    ptype, pdata, occ = row
                    if ptype not in profile:
                        profile[ptype] = []
                    profile[ptype].append({"data": pdata, "count": occ})
                
                # Get emotional tendencies
                c.execute("""SELECT emotion, COUNT(*) as count 
                            FROM conversations WHERE role = 'user' 
                            GROUP BY emotion ORDER BY count DESC""")
                profile["emotional_tendencies"] = {row[0]: row[1] for row in c.fetchall()}
                
                # Get frequent topics
                c.execute("""SELECT topic, COUNT(*) as count 
                            FROM conversations WHERE topic != '' 
                            GROUP BY topic ORDER BY count DESC LIMIT 10""")
                profile["frequent_topics"] = {row[0]: row[1] for row in c.fetchall()}
            finally:
                conn.close()
            return profile
        except Exception:
            return {}
    
    def get_conversation_history(self, limit: int = 50) -> List[Dict]:
        """Get recent conversation history"""
        try:
            conn = sqlite3.connect(str(self.db_path))
            try:
                c = conn.cursor()
                c.execute("""SELECT role, content, emotion, topic, timestamp 
                            FROM conversations ORDER BY timestamp DESC LIMIT ?""", (limit,))
                rows = c.fetchall()
            finally:
                conn.close()
            
            history = []
            for row in reversed(rows):
                history.append({
                    "role": row[0],
                    "content": row[1],
                    "emotion": row[2],
                    "topic": row[3],
                    "timestamp": row[4]
                })
            
            return history
        except Exception:
            return []
    
    def get_stats(self) -> Dict:
        """Get memory statistics"""
        try:
            conn = sqlite3.connect(str(self.db_path))
            try:
                c = conn.cursor()
                
                stats = {}
                c.execute("SELECT COUNT(*) FROM conversations")
                stats["total_conversations"] = c.fetchone()[0]
                
                c.execute("SELECT COUNT(*) FROM conversations WHERE role = 'user'")
                stats["user_messages"] = c.fetchone()[0]
                
                c.execute("SELECT COUNT(*) FROM learned_responses")
                stats["learned_responses"] = c.fetchone()[0]
                
                c.execute("SELECT COUNT(*) FROM user_patterns")
                stats["patterns_learned"] = c.fetchone()[0]
                
                c.execute("SELECT AVG(quality_score) FROM learned_responses")
                row = c.fetchone()
                stats["avg_response_quality"] = round(row[0], 3) if row[0] else 0
            finally:
                conn.close()
            return stats
        except Exception:
            return {}


# Global instance
conversation_memory = ConversationMemory()
