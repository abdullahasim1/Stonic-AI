# =========================================================
# USER BEHAVIOR PROFILER
# Tracks and learns user behavior patterns
# =========================================================

import sqlite3
import json
import time
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from collections import Counter

PROJECT_ROOT = Path(__file__).parent.parent.parent
DB_PATH = PROJECT_ROOT / "data" / "local_ai.db"


class UserProfiler:
    """Tracks user behavior and builds comprehensive profile"""
    
    def __init__(self):
        self.db_path = DB_PATH
        self._init_db()
    
    def _init_db(self):
        """Initialize behavior tracking tables"""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.db_path))
        try:
            c = conn.cursor()
            
            # Daily activity tracking
            c.execute("""CREATE TABLE IF NOT EXISTS daily_activity (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                hour INTEGER,
                activity_type TEXT,
                duration_seconds INTEGER DEFAULT 0,
                details TEXT
            )""")
            
            # User preferences (learned over time)
            c.execute("""CREATE TABLE IF NOT EXISTS user_preferences (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                preference TEXT NOT NULL,
                confidence REAL DEFAULT 0.5,
                evidence_count INTEGER DEFAULT 1,
                last_updated REAL DEFAULT CURRENT_TIMESTAMP
            )""")
            
            # Interaction patterns
            c.execute("""CREATE TABLE IF NOT EXISTS interaction_patterns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pattern_name TEXT NOT NULL,
                pattern_data TEXT NOT NULL,
                frequency INTEGER DEFAULT 1,
                last_seen REAL DEFAULT CURRENT_TIMESTAMP
            )""")
            
            # Mood patterns over time
            c.execute("""CREATE TABLE IF NOT EXISTS mood_patterns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                hour INTEGER,
                dominant_mood TEXT,
                mood_intensity REAL,
                triggers TEXT
            )""")
            
            # Communication style preferences
            c.execute("""CREATE TABLE IF NOT EXISTS communication_style (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                style_element TEXT NOT NULL,
                preference_level REAL DEFAULT 0.5,
                examples TEXT,
                confidence REAL DEFAULT 0.5
            )""")
            
            conn.commit()
        finally:
            conn.close()
    
    def track_activity(self, activity_type: str, duration: int = 0, details: str = ""):
        """Track user activity"""
        try:
            conn = sqlite3.connect(str(self.db_path))
            try:
                c = conn.cursor()
                
                now = datetime.now()
                c.execute("""INSERT INTO daily_activity (date, hour, activity_type, duration_seconds, details) 
                            VALUES (?, ?, ?, ?, ?)""",
                         (now.strftime("%Y-%m-%d"), now.hour, activity_type, duration, details))
                
                conn.commit()
            finally:
                conn.close()
            return True
        except Exception:
            return False
    
    def update_preference(self, category: str, preference: str, confidence: float = 0.6):
        """Update or create user preference"""
        try:
            conn = sqlite3.connect(str(self.db_path))
            try:
                c = conn.cursor()
                
                c.execute("SELECT id, evidence_count, confidence FROM user_preferences WHERE category = ? AND preference = ?",
                         (category, preference))
                row = c.fetchone()
                
                if row:
                    new_count = row[1] + 1
                    new_confidence = min(0.95, (row[2] * 0.7) + (confidence * 0.3))
                    c.execute("UPDATE user_preferences SET evidence_count = ?, confidence = ?, last_updated = ? WHERE id = ?",
                             (new_count, new_confidence, time.time(), row[0]))
                else:
                    c.execute("INSERT INTO user_preferences (category, preference, confidence) VALUES (?, ?, ?)",
                             (category, preference, confidence))
                
                conn.commit()
            finally:
                conn.close()
            return True
        except Exception:
            return False
    
    def track_mood(self, mood: str, intensity: float = 0.5, triggers: str = ""):
        """Track mood pattern"""
        try:
            conn = sqlite3.connect(str(self.db_path))
            try:
                c = conn.cursor()
                
                now = datetime.now()
                c.execute("""INSERT INTO mood_patterns (date, hour, dominant_mood, mood_intensity, triggers) 
                            VALUES (?, ?, ?, ?, ?)""",
                         (now.strftime("%Y-%m-%d"), now.hour, mood, intensity, triggers))
                
                conn.commit()
            finally:
                conn.close()
            return True
        except Exception:
            return False
    
    def update_communication_style(self, element: str, example: str, positive: bool = True):
        """Update communication style preference"""
        try:
            conn = sqlite3.connect(str(self.db_path))
            try:
                c = conn.cursor()
                
                c.execute("SELECT id, preference_level FROM communication_style WHERE style_element = ?", (element,))
                row = c.fetchone()
                
                if row:
                    change = 0.1 if positive else -0.1
                    new_level = max(0.1, min(0.9, row[1] + change))
                    c.execute("UPDATE communication_style SET preference_level = ? WHERE id = ?", (new_level, row[0]))
                else:
                    level = 0.7 if positive else 0.3
                    c.execute("INSERT INTO communication_style (style_element, preference_level, examples) VALUES (?, ?, ?)",
                             (element, level, example))
                
                conn.commit()
            finally:
                conn.close()
            return True
        except Exception:
            return False
    
    def get_active_hours(self) -> List[int]:
        """Get user's typical active hours"""
        try:
            conn = sqlite3.connect(str(self.db_path))
            try:
                c = conn.cursor()
                
                c.execute("""SELECT hour, COUNT(*) as count FROM daily_activity 
                            GROUP BY hour ORDER BY count DESC LIMIT 5""")
                hours = [row[0] for row in c.fetchall()]
            finally:
                conn.close()
            return hours if hours else list(range(9, 18))  # Default 9am-6pm
        except Exception:
            return list(range(9, 18))
    
    def get_preferred_topics(self) -> List[str]:
        """Get user's preferred topics"""
        try:
            conn = sqlite3.connect(str(self.db_path))
            try:
                c = conn.cursor()
                
                c.execute("""SELECT preference, evidence_count FROM user_preferences 
                            WHERE category = 'topic' ORDER BY evidence_count DESC LIMIT 10""")
                topics = [row[0] for row in c.fetchall()]
            finally:
                conn.close()
            return topics
        except Exception:
            return []
    
    def get_mood_patterns(self) -> Dict:
        """Get mood patterns over time"""
        try:
            conn = sqlite3.connect(str(self.db_path))
            try:
                c = conn.cursor()
                
                # Get mood by hour
                c.execute("""SELECT hour, dominant_mood, COUNT(*) as count 
                            FROM mood_patterns 
                            WHERE date >= date('now', '-7 days')
                            GROUP BY hour, dominant_mood""")
                hourly = {}
                for row in c.fetchall():
                    hour, mood, count = row
                    if hour not in hourly:
                        hourly[hour] = {}
                    hourly[hour][mood] = count
                
                # Get overall mood distribution
                c.execute("""SELECT dominant_mood, COUNT(*) as count 
                            FROM mood_patterns 
                            WHERE date >= date('now', '-7 days')
                            GROUP BY dominant_mood""")
                distribution = {row[0]: row[1] for row in c.fetchall()}
            finally:
                conn.close()
            return {"hourly": hourly, "distribution": distribution}
        except Exception:
            return {"hourly": {}, "distribution": {}}
    
    def get_communication_style(self) -> Dict:
        """Get communication style preferences"""
        try:
            conn = sqlite3.connect(str(self.db_path))
            try:
                c = conn.cursor()
                
                c.execute("SELECT style_element, preference_level FROM communication_style")
                styles = {row[0]: row[1] for row in c.fetchall()}
            finally:
                conn.close()
            return styles
        except Exception:
            return {}
    
    def get_full_profile(self) -> Dict:
        """Get comprehensive user profile"""
        return {
            "active_hours": self.get_active_hours(),
            "preferred_topics": self.get_preferred_topics(),
            "mood_patterns": self.get_mood_patterns(),
            "communication_style": self.get_communication_style(),
            "preferences": self._get_all_preferences()
        }
    
    def _get_all_preferences(self) -> Dict:
        """Get all preferences organized by category"""
        try:
            conn = sqlite3.connect(str(self.db_path))
            try:
                c = conn.cursor()
                
                c.execute("SELECT category, preference, confidence FROM user_preferences ORDER BY confidence DESC")
                prefs = {}
                for row in c.fetchall():
                    cat, pref, conf = row
                    if cat not in prefs:
                        prefs[cat] = []
                    prefs[cat].append({"preference": pref, "confidence": conf})
            finally:
                conn.close()
            return prefs
        except Exception:
            return {}


# Global instance
user_profiler = UserProfiler()
