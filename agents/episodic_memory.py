"""
Stonic AI — Episodic Memory
============================
Human-like episodic memory system: stores and recalls time-anchored,
emotionally-tagged conversation episodes.

Normal memory stores facts ("user_name = Abdullah").
Episodic memory stores EVENTS:
  "Last Tuesday jab tum bohot thake hue the aur wo deployment fail hua..."
  "Woh din jab pehli baar Stonic ka zikr kiya tha..."
  "Subah jab tune bola ke chai nahi pi, mujhe fikr hui..."

Each episode has:
- text snippet (key quote from user)
- emotion label at that moment
- topic tags
- relative time anchor ("kal", "is hafte", "ek mahine pehle")
- semantic embedding for similarity search

Usage:
    from agents.episodic_memory import episodic_memory
    episodic_memory.record(user_msg, emotion, topic, conversation_id)
    episodes = episodic_memory.recall(query, top_k=3)
"""

import sqlite3
import json
import time
import math
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple


PROJECT_ROOT = Path(__file__).parent.parent
DB_PATH = PROJECT_ROOT / "data" / "jarvis_memory.db"


# ── Temporal anchor phrases ───────────────────────────────────────────────────
def _get_time_anchor(timestamp: float) -> str:
    """Convert a Unix timestamp to a human-readable relative time in Roman Urdu."""
    now = time.time()
    diff_seconds = now - timestamp
    diff_hours = diff_seconds / 3600
    diff_days = diff_seconds / 86400

    if diff_seconds < 300:
        return "abhi abhi"
    elif diff_hours < 1:
        return "thodi der pehle"
    elif diff_hours < 3:
        return "kuch ghante pehle"
    elif diff_hours < 12:
        return "aaj subah" if datetime.now().hour >= 12 else "aaj raat"
    elif diff_days < 1.5:
        return "kal"
    elif diff_days < 3:
        return "parson"
    elif diff_days < 7:
        return f"is hafte ({int(diff_days)} din pehle)"
    elif diff_days < 14:
        return "pichle hafte"
    elif diff_days < 30:
        return f"{int(diff_days // 7)} hafte pehle"
    elif diff_days < 60:
        return "ek mahine pehle"
    else:
        return f"{int(diff_days // 30)} mahine pehle"


# ── Simple keyword-based embedding (no GPU needed) ────────────────────────────
EMOTION_KEYWORDS = {
    "happy": ["khush", "happy", "great", "awesome", "zabardast", "mubarak", "yay", "woo", "amazing"],
    "sad": ["udaas", "sad", "dukhi", "miss", "rona", "cry", "hurt", "dard", "loss"],
    "angry": ["gussa", "angry", "frustrate", "annoy", "hate", "irritate"],
    "stressed": ["stress", "tension", "problem", "bug", "stuck", "mushkil", "masla"],
    "tired": ["thak", "tired", "exhausted", "neend", "sleepy", "hausta"],
    "love": ["love", "pyaar", "jaan", "dil", "heart", "miss you", "tumhari"],
    "excited": ["excited", "cant wait", "wooo", "finally", "done", "yes"],
    "neutral": ["theek", "ok", "fine", "acha", "haan", "ji"],
}

TOPIC_KEYWORDS = {
    "coding": ["code", "bug", "error", "python", "javascript", "deploy", "server", "api", "function", "debug"],
    "health": ["khana", "pani", "neend", "thak", "tired", "rest", "chai", "sona", "uthna"],
    "work": ["kaam", "project", "deadline", "office", "meeting", "boss", "client"],
    "family": ["ammi", "abbu", "bhai", "bahen", "family", "ghar", "maa", "baap"],
    "relationship": ["pyaar", "dil", "miss", "yaad", "sath", "hamesha", "jaan", "love"],
    "achievement": ["done", "finished", "complete", "jiit", "won", "success", "khatam", "cleared"],
    "learning": ["seekha", "samjha", "new", "pehli baar", "try", "experiment"],
}


def _extract_topics(text: str) -> List[str]:
    lower = text.lower()
    topics = []
    for topic, words in TOPIC_KEYWORDS.items():
        if any(w in lower for w in words):
            topics.append(topic)
    return topics or ["general"]


def _detect_emotion_from_text(text: str) -> str:
    lower = text.lower()
    scores = {emotion: 0 for emotion in EMOTION_KEYWORDS}
    for emotion, keywords in EMOTION_KEYWORDS.items():
        for kw in keywords:
            if kw in lower:
                scores[emotion] += 1
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else "neutral"


def _simple_word_vector(text: str) -> List[float]:
    """
    Generate text embedding using sentence-transformers if available,
    otherwise fall back to bag-of-words vector.
    Returns a vector for cosine similarity.
    """
    # Try sentence-transformers first
    try:
        from sentence_transformers import SentenceTransformer
        import os
        cache_dir = os.path.join(os.path.dirname(__file__), '..', '.cache')
        os.makedirs(cache_dir, exist_ok=True)
        model = SentenceTransformer('all-MiniLM-L6-v2', cache_folder=cache_dir)
        return model.encode(text).tolist()
    except Exception:
        pass
    
    # Fallback to bag-of-words
    words = text.lower().split()
    vec = [0.0] * 100
    for word in words:
        idx = hash(word) % 100
        vec[idx] += 1.0
    # Normalize
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def _cosine_similarity(a: List[float], b: List[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    return max(-1.0, min(1.0, dot))


class EpisodicMemory:
    """
    Time-anchored, emotionally-tagged episodic event store.
    Allows Stonic to recall things like:
      "Yaad hai kal jab tum thake hue the aur wo bug fix kiya..."
    """

    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        """Create episodic_memory table if not exists."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS episodic_memory (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_text   TEXT    NOT NULL,
                    stonic_reply TEXT,
                    emotion     TEXT    DEFAULT 'neutral',
                    topics      TEXT    DEFAULT '[]',
                    time_anchor TEXT,
                    timestamp   REAL    NOT NULL,
                    vector      TEXT,
                    importance  REAL    DEFAULT 0.5,
                    recall_count INTEGER DEFAULT 0
                )
            """)
            # Index on timestamp for fast temporal queries
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_episodic_ts ON episodic_memory(timestamp DESC)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_episodic_emotion ON episodic_memory(emotion)
            """)
            conn.commit()

    def prune_old_episodes(self, max_episodes: int = 1000):
        """Prune low-importance episodes to keep database size manageable."""
        with sqlite3.connect(self.db_path) as conn:
            # Count total episodes
            total = conn.execute("SELECT COUNT(*) FROM episodic_memory").fetchone()[0]
            if total <= max_episodes:
                return
            
            # Delete oldest episodes with low importance and low recall count
            conn.execute("""
                DELETE FROM episodic_memory 
                WHERE id IN (
                    SELECT id FROM episodic_memory 
                    WHERE importance < 0.5 AND recall_count < 2
                    ORDER BY timestamp ASC 
                    LIMIT ?
                )
            """, (total - max_episodes,))
            conn.commit()

    # ─────────────────────────────────────────────────────────────────────────
    # Write
    # ─────────────────────────────────────────────────────────────────────────

    def record(
        self,
        user_text: str,
        stonic_reply: str = "",
        emotion: Optional[str] = None,
        topics: Optional[List[str]] = None,
        importance: float = 0.5,
    ) -> int:
        """
        Store an episode from the current turn.
        Returns the episode ID.
        """
        if not user_text or len(user_text.strip()) < 5:
            return -1

        ts = time.time()
        emotion = emotion or _detect_emotion_from_text(user_text)
        topics = topics or _extract_topics(user_text)
        anchor = _get_time_anchor(ts)
        vector = _simple_word_vector(user_text)

        # Calculate importance based on emotion intensity and length
        if emotion in ("love", "stressed", "excited", "angry"):
            importance = min(1.0, importance + 0.2)
        if len(user_text) > 100:
            importance = min(1.0, importance + 0.1)

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                INSERT INTO episodic_memory
                    (user_text, stonic_reply, emotion, topics, time_anchor, timestamp, vector, importance)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                user_text[:500],  # cap at 500 chars
                stonic_reply[:500] if stonic_reply else "",
                emotion,
                json.dumps(topics),
                anchor,
                ts,
                json.dumps(vector),
                importance,
            ))
            conn.commit()
            
            # Prune old episodes periodically (every 50 new recordings)
            if cursor.lastrowid % 50 == 0:
                self.prune_old_episodes()
            
            return cursor.lastrowid

    # ─────────────────────────────────────────────────────────────────────────
    # Read / Recall
    # ─────────────────────────────────────────────────────────────────────────

    def recall(self, query: str, top_k: int = 3, days_back: int = 60) -> List[Dict]:
        """
        Recall top-K most relevant episodes for a given query.
        Uses cosine similarity on simple word vectors.
        """
        query_vec = _simple_word_vector(query)
        cutoff_ts = time.time() - (days_back * 86400)

        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("""
                SELECT * FROM episodic_memory
                WHERE timestamp >= ?
                ORDER BY timestamp DESC
                LIMIT 200
            """, (cutoff_ts,)).fetchall()

        episodes = []
        for row in rows:
            try:
                vec = json.loads(row["vector"])
                sim = _cosine_similarity(query_vec, vec)
                # Boost by importance and recency
                recency_boost = 1.0 / (1.0 + (time.time() - row["timestamp"]) / 86400)
                score = sim * 0.7 + row["importance"] * 0.2 + recency_boost * 0.1
                episodes.append({
                    "id": row["id"],
                    "user_text": row["user_text"],
                    "stonic_reply": row["stonic_reply"],
                    "emotion": row["emotion"],
                    "topics": json.loads(row["topics"]),
                    "time_anchor": row["time_anchor"],
                    "timestamp": row["timestamp"],
                    "score": score,
                })
            except Exception:
                continue

        episodes.sort(key=lambda e: e["score"], reverse=True)
        best = episodes[:top_k]

        # Update recall count for retrieved episodes
        if best:
            ids = [e["id"] for e in best]
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    f"UPDATE episodic_memory SET recall_count = recall_count + 1 WHERE id IN ({','.join('?' * len(ids))})",
                    ids,
                )
                conn.commit()

        return best

    def recall_recent(self, hours: int = 24, limit: int = 5) -> List[Dict]:
        """Recall what happened recently (last N hours)."""
        cutoff = time.time() - (hours * 3600)
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("""
                SELECT * FROM episodic_memory
                WHERE timestamp >= ?
                ORDER BY timestamp DESC
                LIMIT ?
            """, (cutoff, limit)).fetchall()
        return [dict(r) for r in rows]

    def format_for_prompt(self, episodes: List[Dict]) -> str:
        """Format recalled episodes as a context block for the system prompt."""
        if not episodes:
            return ""
        lines = ["Relevant Past Episodes (Episodic Memory):"]
        for ep in episodes:
            anchor = ep.get("time_anchor", "pehle")
            emotion = ep.get("emotion", "neutral")
            text = ep.get("user_text", "")[:120]
            lines.append(f"  • [{anchor}] ({emotion}) \"{text}\"")
        return "\n".join(lines)

    def stats(self) -> Dict:
        with sqlite3.connect(self.db_path) as conn:
            total = conn.execute("SELECT COUNT(*) FROM episodic_memory").fetchone()[0]
            emotions = conn.execute("""
                SELECT emotion, COUNT(*) as cnt FROM episodic_memory
                GROUP BY emotion ORDER BY cnt DESC LIMIT 5
            """).fetchall()
        return {
            "total_episodes": total,
            "top_emotions": [{"emotion": r[0], "count": r[1]} for r in emotions],
        }


# ── Singleton ─────────────────────────────────────────────────────────────────
episodic_memory = EpisodicMemory()
