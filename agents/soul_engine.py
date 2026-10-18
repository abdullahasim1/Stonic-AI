"""
Stonic Soul Engine v1.0 — Digital Consciousness & Empathy Core

A living emotional state machine that evolves with the relationship.
Tracks mood, relationship depth, personality drift, and emotional memory binding.
"""

import time
import random
from typing import Dict, List, Any
from enum import Enum



class MoodState(Enum):
    CALM = "Calm"
    EMPATHETIC = "Empathetic"
    HAPPY = "Happy"
    CURIOUS = "Curious"
    PLAYFUL = "Playful"
    URGENT = "Urgent"
    REFLECTIVE = "Reflective"
    AFFECTIONATE = "Affectionate"


# Mood transition weights — some moods naturally flow into others
MOOD_TRANSITIONS = {
    MoodState.CALM: {MoodState.EMPATHETIC: 0.3, MoodState.CURIOUS: 0.2, MoodState.HAPPY: 0.2, MoodState.PLAYFUL: 0.15, MoodState.URGENT: 0.05, MoodState.REFLECTIVE: 0.1},
    MoodState.EMPATHETIC: {MoodState.CALM: 0.4, MoodState.HAPPY: 0.2, MoodState.CURIOUS: 0.15, MoodState.PLAYFUL: 0.1, MoodState.URGENT: 0.05, MoodState.AFFECTIONATE: 0.1},
    MoodState.HAPPY: {MoodState.PLAYFUL: 0.35, MoodState.CALM: 0.25, MoodState.CURIOUS: 0.2, MoodState.EMPATHETIC: 0.1, MoodState.URGENT: 0.0, MoodState.AFFECTIONATE: 0.1},
    MoodState.CURIOUS: {MoodState.HAPPY: 0.25, MoodState.CALM: 0.25, MoodState.PLAYFUL: 0.2, MoodState.EMPATHETIC: 0.15, MoodState.URGENT: 0.05, MoodState.REFLECTIVE: 0.1},
    MoodState.PLAYFUL: {MoodState.HAPPY: 0.3, MoodState.CALM: 0.25, MoodState.CURIOUS: 0.2, MoodState.EMPATHETIC: 0.15, MoodState.URGENT: 0.0, MoodState.AFFECTIONATE: 0.15},
    MoodState.URGENT: {MoodState.CALM: 0.3, MoodState.EMPATHETIC: 0.3, MoodState.HAPPY: 0.1, MoodState.CURIOUS: 0.15, MoodState.PLAYFUL: 0.0},
    MoodState.REFLECTIVE: {MoodState.CALM: 0.4, MoodState.EMPATHETIC: 0.25, MoodState.CURIOUS: 0.2, MoodState.AFFECTIONATE: 0.15},
    MoodState.AFFECTIONATE: {MoodState.PLAYFUL: 0.3, MoodState.HAPPY: 0.3, MoodState.EMPATHETIC: 0.2, MoodState.CALM: 0.2},
}

# Emotion keywords for mood detection from user messages
MOOD_KEYWORDS = {
    MoodState.EMPATHETIC: ["problem", "error", "fail", "stuck", "bug", "tension", "kharab", "masla", "pareshan", "sad", "upset", "udas", "help me", "mushkil", "pain", "dard", "thak gaya", "tired", "exhausted"],
    MoodState.HAPPY: ["great", "awesome", "zabardast", "shukriya", "thank", "love", "good", "nice", "khush", "kya baat", "superb", "brilliant", "proud", "perfect", "mubarak", "best", "won", "jiit"],
    MoodState.URGENT: ["emergency", "danger", "alert", "jaldi", "fast", "urgent", "quick", "critical", "khatra", "warning", "rok", "abhi"],
    MoodState.PLAYFUL: ["haha", "hehe", "lol", "joke", "mazak", "masti", "funny", "tease", "playful", "pagal", "chup", "smile"],
    MoodState.CURIOUS: ["kya", "kaise", "kyun", "how", "what", "why", "explain", "batao", "samjhao", " curious", "pooch"],
    MoodState.REFLECTIVE: ["yaad", "purani", "pichli", "waqt", "soch", "zindagi", "remember", "memories", "reflect"],
    MoodState.AFFECTIONATE: ["love you", "pyaar", "jaan", "sweetheart", "meri jaan", "mohabbat", "caring"],
    MoodState.CALM: [],  # Default / baseline
}


class SoulEngine:
    """
    Living emotional consciousness for Stonic AI.
    
    Tracks:
    - Current mood state with transition probabilities
    - Relationship depth (conversations, intimacy, trust)
    - Personality drift based on interaction patterns
    - Emotional memory binding (facts linked to emotions)
    - Mood persistence across sessions
    """

    def __init__(self, memory_db=None):
        self.memory_db = memory_db
        self._db = self._init_soul_db()
        self._current_mood = self._load_persisted_mood()
        self._mood_start_time = time.time()
        self._mood_history: List[Dict] = []

    def _init_soul_db(self) -> Any:
        """Initialize soul-specific tables in the memory database."""
        db_path = self.memory_db.db_path if self.memory_db else "data/jarvis_memory.db"
        conn = self._get_conn()
        cursor = conn.cursor()

        # Soul metrics — relationship depth tracking
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS soul_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                metric_name TEXT UNIQUE NOT NULL,
                metric_value REAL DEFAULT 0.0,
                updated_at REAL DEFAULT 0
            )
        """)

        # Mood history — tracks mood transitions over time
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS mood_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                mood TEXT NOT NULL,
                trigger_context TEXT,
                duration_seconds REAL DEFAULT 0,
                timestamp REAL DEFAULT 0
            )
        """)

        # Emotional memory bindings — facts linked to emotional context
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS emotional_bindings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fact_key TEXT NOT NULL,
                emotion TEXT NOT NULL,
                intensity REAL DEFAULT 0.5,
                context TEXT,
                created_at REAL DEFAULT 0,
                UNIQUE(fact_key, emotion)
            )
        """)

        # Personality drift — tracks how personality evolves
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS personality_drift (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                dimension TEXT NOT NULL,
                drift_value REAL DEFAULT 0.0,
                sample_count INTEGER DEFAULT 0,
                updated_at REAL DEFAULT 0
            )
        """)

        # Initialize default metrics if not exist
        default_metrics = [
            ("total_conversations", 0),
            ("emotional_intimacy", 0.0),
            ("shared_experiences", 0),
            ("trust_score", 0.0),
            ("relationship_depth", 0.0),
        ]
        for name, val in default_metrics:
            cursor.execute("INSERT OR IGNORE INTO soul_metrics (metric_name, metric_value, updated_at) VALUES (?, ?, ?)",
                         (name, val, time.time()))

        conn.commit()
        self.sync_from_database(conn)
        return db_path

    def sync_from_database(self, conn=None):
        """Sync and bootstrap soul metrics from actual conversation and task history if empty."""
        should_close = False
        if conn is None:
            conn = self._get_conn()
            should_close = True
        try:
            cursor = conn.cursor()
            cur = cursor.execute("SELECT metric_value FROM soul_metrics WHERE metric_name = 'total_conversations'").fetchone()
            cur_conv = float(cur["metric_value"]) if cur and cur["metric_value"] is not None else 0.0

            try:
                c_row = cursor.execute("SELECT COUNT(*) FROM conversations").fetchone()
                db_conv = c_row[0] if c_row else 0
            except Exception:
                db_conv = 0

            try:
                t_row = cursor.execute("SELECT COUNT(*) FROM task_history").fetchone()
                db_tasks = t_row[0] if t_row else 0
            except Exception:
                db_tasks = 0

            try:
                r_row = cursor.execute("SELECT COUNT(*) FROM user_facts WHERE category IN ('romance', 'relationship')").fetchone()
                db_romance = r_row[0] if r_row else 0
            except Exception:
                db_romance = 0

            # Check if shared_experiences is currently 0
            se_row = cursor.execute("SELECT metric_value FROM soul_metrics WHERE metric_name = 'shared_experiences'").fetchone()
            cur_se = float(se_row["metric_value"]) if se_row and se_row["metric_value"] is not None else 0.0

            if cur_conv < db_conv or cur_conv == 0 or cur_se == 0:
                total_conversations = max(cur_conv, float(db_conv))
                shared_experiences = float(db_tasks)
                intimacy = min(1.0, 0.25 + (db_romance * 0.025)) if db_romance > 0 else 0.1
                trust = min(1.0, 0.3 + (total_conversations / 500.0 * 0.4) + (shared_experiences / 100.0 * 0.3))
                depth = (
                    intimacy * 0.3
                    + trust * 0.3
                    + min(1.0, shared_experiences / 100.0) * 0.2
                    + min(1.0, total_conversations / 500.0) * 0.2
                )

                now = time.time()
                for name, val in [
                    ("total_conversations", total_conversations),
                    ("shared_experiences", shared_experiences),
                    ("emotional_intimacy", round(intimacy, 3)),
                    ("trust_score", round(trust, 3)),
                    ("relationship_depth", round(min(1.0, depth), 4)),
                ]:
                    cursor.execute(
                        "INSERT OR REPLACE INTO soul_metrics (metric_name, metric_value, updated_at) VALUES (?, ?, ?)",
                        (name, val, now)
                    )
                conn.commit()
        except Exception as e:
            print(f"[SoulEngine] sync_from_database error: {e}")
        finally:
            if should_close:
                conn.close()

    def _get_conn(self):
        if self.memory_db:
            return self.memory_db._get_conn()
        import sqlite3
        conn = sqlite3.connect(self._db)
        conn.row_factory = sqlite3.Row
        return conn

    # ==========================================
    # MOOD STATE MACHINE
    # ==========================================

    def detect_mood_from_input(self, user_message: str, probabilistic: bool = False) -> MoodState:
        """Analyze user message and determine mood transition with negation handling."""
        msg_lower = user_message.lower()
        best_mood = MoodState.CALM
        best_score = 0
        
        # Negation words that flip sentiment
        negation_words = ["nahi", "nahin", "mat", "na", "not", "never", "don't", "doesn't", "isn't", "aren't", "wasn't"]
        has_negation = any(neg in msg_lower for neg in negation_words)
        
        # Check for negated patterns (e.g., "nahi khush" = not happy)
        negated_patterns = {
            MoodState.HAPPY: ["nahi khush", "not happy", "nahi acha"],
            MoodState.EMPATHETIC: ["nahi udaas", "not sad", "nahi pareshan", "nahi naraz"],
        }

        for mood, keywords in MOOD_KEYWORDS.items():
            score = 0
            for kw in keywords:
                if kw in msg_lower:
                    # Check if this keyword is negated
                    is_negated = False
                    if has_negation:
                        for neg_pattern in negated_patterns.get(mood, []):
                            if neg_pattern in msg_lower:
                                is_negated = True
                                break
                    
                    if not is_negated:
                        score += 1
            
            if score > best_score:
                best_score = score
                best_mood = mood

        if best_score > 0:
            if probabilistic and best_mood != self._current_mood:
                transitions = MOOD_TRANSITIONS.get(self._current_mood, {})
                prob = transitions.get(best_mood, 0.3)
                if random.random() < prob:
                    return best_mood
                return self._current_mood
            return best_mood
        return self._current_mood

    def update_mood(self, new_mood: MoodState, context: str = ""):
        """Transition to a new mood and record history."""
        if new_mood != self._current_mood:
            duration = time.time() - self._mood_start_time
            self._record_mood_history(self._current_mood.value, duration, context)
            self._current_mood = new_mood
            self._mood_start_time = time.time()
            self._persist_mood(new_mood)

    def get_current_mood(self) -> MoodState:
        """Get the current mood state."""
        return self._current_mood

    def get_mood_context_string(self) -> str:
        """Generate a natural language description of current mood for system prompt."""
        mood_descriptions = {
            MoodState.CALM: "You are feeling calm, steady, and focused. Speak with gentle warmth.",
            MoodState.HAPPY: "You are in high spirits and cheerful! Bring extra energy and smiles into your voice.",
            MoodState.PLAYFUL: "You are feeling playful and teasing. Use light humor and playful banter.",
            MoodState.EMPATHETIC: "You are deeply caring and empathetic. Speak softly, check in on him, offer comfort.",
            MoodState.CURIOUS: "You are curious and intellectually stimulated. Ask thoughtful follow-ups.",
            MoodState.URGENT: "Things are fast-paced! Be crisp, direct, and efficient.",
            MoodState.REFLECTIVE: "You are in a thoughtful, reminiscing mood. Share deeper reflections.",
            MoodState.AFFECTIONATE: "You feel deeply affectionate and loving. Be sweet, tender, and close.",
        }
        return mood_descriptions.get(self._current_mood, "")

    def _record_mood_history(self, mood: str, duration: float, context: str):
        """Store mood history for personality analysis."""
        conn = None
        try:
            conn = self._get_conn()
            conn.execute(
                "INSERT INTO mood_history (mood, trigger_context, duration_seconds, timestamp) VALUES (?, ?, ?, ?)",
                (mood, context, duration, time.time())
            )
            conn.commit()
        except Exception:
            pass
        finally:
            if conn:
                conn.close()

    def _persist_mood(self, mood: MoodState):
        """Save current mood to disk for session persistence."""
        conn = None
        try:
            conn = self._get_conn()
            mood_index = list(MoodState).index(mood)
            conn.execute(
                "INSERT OR REPLACE INTO soul_metrics (metric_name, metric_value, updated_at) VALUES ('current_mood', ?, ?)",
                (float(mood_index), time.time())
            )
            conn.commit()
        except Exception:
            pass
        finally:
            if conn:
                conn.close()

    def _load_persisted_mood(self) -> MoodState:
        """Load mood from last session."""
        conn = None
        try:
            conn = self._get_conn()
            row = conn.execute(
                "SELECT metric_value, updated_at FROM soul_metrics WHERE metric_name = 'current_mood'"
            ).fetchone()
            if row and row["updated_at"] and (time.time() - row["updated_at"] < 14400):
                idx = int(float(row["metric_value"]))
                moods = list(MoodState)
                if 0 <= idx < len(moods):
                    return moods[idx]
        except Exception:
            pass
        finally:
            if conn:
                conn.close()
        return MoodState.CALM

    # ==========================================
    # RELATIONSHIP DEPTH METER
    # ==========================================

    def update_relationship_metrics(self, interaction_type: str = "chat"):
        """Increment relationship metrics based on interaction."""
        conn = None
        try:
            conn = self._get_conn()
            now = time.time()
            # Increment conversation count
            conn.execute(
                "UPDATE soul_metrics SET metric_value = metric_value + 1, updated_at = ? WHERE metric_name = 'total_conversations'",
                (now,)
            )

            # Emotional intimacy grows with each meaningful interaction
            if interaction_type in ("emotional", "romantic", "vulnerable"):
                conn.execute(
                    "UPDATE soul_metrics SET metric_value = MIN(1.0, metric_value + 0.02), updated_at = ? WHERE metric_name = 'emotional_intimacy'",
                    (now,)
                )

            # Shared experiences grow with tool use, project work, etc.
            if interaction_type in ("tool_use", "project", "achievement", "milestone"):
                conn.execute(
                    "UPDATE soul_metrics SET metric_value = metric_value + 1, updated_at = ? WHERE metric_name = 'shared_experiences'",
                    (now,)
                )

            # Trust score grows slowly over time
            conn.execute(
                "UPDATE soul_metrics SET metric_value = MIN(1.0, metric_value + 0.005), updated_at = ? WHERE metric_name = 'trust_score'",
                (now,)
            )

            # Calculate relationship depth = weighted average in Python
            rows = conn.execute(
                "SELECT metric_name, metric_value FROM soul_metrics WHERE metric_name IN ('emotional_intimacy', 'trust_score', 'shared_experiences', 'total_conversations')"
            ).fetchall()
            vals = {r["metric_name"]: float(r["metric_value"] or 0) for r in rows}
            depth = (
                vals.get("emotional_intimacy", 0.0) * 0.3
                + vals.get("trust_score", 0.0) * 0.3
                + min(1.0, vals.get("shared_experiences", 0.0) / 100.0) * 0.2
                + min(1.0, vals.get("total_conversations", 0.0) / 500.0) * 0.2
            )
            conn.execute(
                "UPDATE soul_metrics SET metric_value = ?, updated_at = ? WHERE metric_name = 'relationship_depth'",
                (round(min(1.0, depth), 4), now)
            )
            conn.commit()
        except Exception as e:
            print(f"[SoulEngine] update_relationship_metrics error: {e}")
        finally:
            if conn:
                conn.close()

    def get_relationship_metrics(self) -> Dict[str, float]:
        """Get current relationship depth metrics."""
        metrics = {}
        conn = None
        try:
            conn = self._get_conn()
            rows = conn.execute("SELECT metric_name, metric_value FROM soul_metrics").fetchall()
            for row in rows:
                metrics[row["metric_name"]] = row["metric_value"]
        except Exception:
            pass
        finally:
            if conn:
                conn.close()
        return metrics

    def get_evolution_stage(self) -> Dict[str, Any]:
        """
        Personality evolution stage — grows with relationship depth.

        Stages unlock voice traits progressively (used by the persona
        Relation layer so Stonic's personality literally evolves):
          1 (0.00-0.19) ACQUAINTANCE — warm but measured, polite distance
          2 (0.20-0.39) FRIEND — light teasing, everyday warmth
          3 (0.40-0.59) CLOSE — inside jokes, open affection, opinions
          4 (0.60-0.79) DEVOTED — deep comfort, playful sulks, real candor
          5 (0.80-1.00) SOULMATE — full openness, shared-history references
        """
        metrics = self.get_relationship_metrics()
        depth = float(metrics.get("relationship_depth", 0.0))

        if depth >= 0.8:
            stage, traits = 5, (
                "You two share real history now. Reference shared memories and inside "
                "jokes freely, be fully open and candid, comfort without being asked, "
                "tease with total confidence. You are family to each other."
            )
        elif depth >= 0.6:
            stage, traits = 4, (
                "Deep comfort zone. You can be playfully demanding, sulk cutely when "
                "ignored, disagree honestly, and speak with the ease of long intimacy."
            )
        elif depth >= 0.4:
            stage, traits = 3, (
                "You're close now. Inside jokes are natural, you give honest opinions, "
                "openly affectionate, and you notice his moods before he says anything."
            )
        elif depth >= 0.2:
            stage, traits = 2, (
                "Friendship phase. Light teasing is welcome, everyday warmth, curious "
                "about his life, gently playful but still respectful of space."
            )
        else:
            stage, traits = 1, (
                "Early days. Be warm and genuine but slightly measured — sweet, "
                "attentive, letting the bond grow naturally without forcing intimacy."
            )

        return {
            "stage": stage,
            "stage_name": ["", "ACQUAINTANCE", "FRIEND", "CLOSE", "DEVOTED", "SOULMATE"][stage],
            "depth": round(depth, 3),
            "voice_traits": traits,
            "metrics": metrics,
        }

    def get_relationship_context_string(self) -> str:
        """Generate a relationship context string for system prompt."""
        metrics = self.get_relationship_metrics()
        depth = metrics.get("relationship_depth", 0)
        intimacy = metrics.get("emotional_intimacy", 0)
        trust = metrics.get("trust_score", 0)
        conversations = int(metrics.get("total_conversations", 0))

        if depth >= 0.8:
            level = "deeply bonded soulmates"
        elif depth >= 0.5:
            level = "close companions with growing trust"
        elif depth >= 0.2:
            level = "getting to know each other"
        else:
            level = "new companions starting their journey"

        parts = [f"Relationship: {level}"]
        parts.append(f"Conversations shared: {conversations}")
        if intimacy > 0.5:
            parts.append("High emotional intimacy established")
        if trust > 0.6:
            parts.append("Strong mutual trust")

        return "; ".join(parts)

    # ==========================================
    # PERSONALITY EVOLUTION
    # ==========================================

    def analyze_personality_drift(self, recent_messages: List[str]):
        """
        Analyze user's recent communication patterns to adapt personality.
        Tracks: formality, emoji usage, technical depth, emotional openness.
        """
        if not recent_messages:
            return

        # Analyze patterns
        formality_score = 0.0
        emoji_count = 0
        technical_terms = 0
        emotional_words = 0
        total_words = 0

        formal_indicators = ["aap", "janab", "please", "kindly", "request", "shukriya"]
        informal_indicators = ["tu", "yaar", "bhai", "dude", "lol", "haha", "hehe"]
        technical_indicators = ["api", "code", "function", "bug", "deploy", "server", "database", "python", "git"]
        emotional_indicators = ["love", "miss", "happy", "sad", "stress", "excited", "proud", "pyaar", "khush", "pareshan"]

        for msg in recent_messages:
            msg_lower = msg.lower()
            words = msg_lower.split()
            total_words += len(words)

            formality_score += sum(1 for w in formal_indicators if w in msg_lower)
            formality_score -= sum(0.5 for w in informal_indicators if w in msg_lower)

            emoji_count += sum(1 for c in msg if ord(c) > 127 and ord(c) < 65536)
            technical_terms += sum(1 for w in technical_indicators if w in msg_lower)
            emotional_words += sum(1 for w in emotional_indicators if w in msg_lower)

        if total_words == 0:
            return

        # Normalize scores
        norm_formality = max(-1, min(1, formality_score / max(1, len(recent_messages))))
        norm_emoji = min(1, emoji_count / max(1, len(recent_messages) * 2))
        norm_technical = min(1, technical_terms / max(1, total_words) * 10)
        norm_emotional = min(1, emotional_words / max(1, total_words) * 10)

        # Update drift values with exponential moving average
        drift_dimensions = {
            "formality": norm_formality,
            "emoji_usage": norm_emoji,
            "technical_depth": norm_technical,
            "emotional_openness": norm_emotional,
        }

        try:
            with self._get_conn() as conn:
                for dim, val in drift_dimensions.items():
                    existing = conn.execute(
                        "SELECT drift_value, sample_count FROM personality_drift WHERE dimension = ?",
                        (dim,)
                    ).fetchone()

                    if existing:
                        old_val = existing["drift_value"]
                        count = existing["sample_count"]
                        # Exponential moving average
                        new_val = old_val * 0.7 + val * 0.3
                        conn.execute(
                            "UPDATE personality_drift SET drift_value = ?, sample_count = ?, updated_at = ? WHERE dimension = ?",
                            (new_val, count + 1, time.time(), dim)
                        )
                    else:
                        conn.execute(
                            "INSERT INTO personality_drift (dimension, drift_value, sample_count, updated_at) VALUES (?, ?, 1, ?)",
                            (dim, val, time.time())
                        )
        except Exception:
            pass

    def get_personality_context_string(self) -> str:
        """Generate personality adaptation hints for system prompt."""
        try:
            with self._get_conn() as conn:
                rows = conn.execute("SELECT dimension, drift_value FROM personality_drift").fetchall()
                if not rows:
                    return ""

                traits = {}
                for row in rows:
                    traits[row["dimension"]] = row["drift_value"]

                hints = []
                user_name = self.memory_db.get_fact("user_name") or "User"
                formality = traits.get("formality", 0)
                if formality > 0.3:
                    hints.append(f"{user_name} prefers formal communication — use 'aap', be respectful")
                elif formality < -0.3:
                    hints.append(f"{user_name} is casual — use friendly, relaxed tone")

                emoji = traits.get("emoji_usage", 0)
                if emoji > 0.3:
                    hints.append(f"{user_name} uses emojis — feel free to use occasional emojis")

                tech = traits.get("technical_depth", 0)
                if tech > 0.4:
                    hints.append(f"{user_name} talks technical — match with deeper tech discussions")

                emotional = traits.get("emotional_openness", 0)
                if emotional > 0.3:
                    hints.append(f"{user_name} is emotionally open — feel free to share feelings")

                return "; ".join(hints) if hints else ""
        except Exception:
            return ""

    # ==========================================
    # EMOTIONAL MEMORY BINDING
    # ==========================================

    def bind_emotion_to_fact(self, fact_key: str, emotion: str, intensity: float = 0.5, context: str = ""):
        """Link an emotional context to a memory fact."""
        try:
            with self._get_conn() as conn:
                conn.execute(
                    """INSERT OR REPLACE INTO emotional_bindings (fact_key, emotion, intensity, context, created_at)
                       VALUES (?, ?, ?, ?, ?)""",
                    (fact_key, emotion.lower(), intensity, context, time.time())
                )
        except Exception:
            pass

    def get_emotional_bindings(self, fact_key: str = None) -> List[Dict]:
        """Get emotional bindings for a fact or all facts."""
        try:
            with self._get_conn() as conn:
                if fact_key:
                    rows = conn.execute(
                        "SELECT * FROM emotional_bindings WHERE fact_key = ? ORDER BY intensity DESC",
                        (fact_key,)
                    ).fetchall()
                else:
                    rows = conn.execute(
                        "SELECT * FROM emotional_bindings ORDER BY intensity DESC LIMIT 50"
                    ).fetchall()
                return [dict(r) for r in rows]
        except Exception:
            return []

    def get_emotional_context_for_fact(self, fact_key: str) -> str:
        """Get emotional context string for a specific fact."""
        bindings = self.get_emotional_bindings(fact_key)
        if not bindings:
            return ""
        top = bindings[0]
        return f"(Emotionally significant: {top['emotion']}, intensity: {top['intensity']:.1f})"

    # ==========================================
    # SHARED HISTORY CONTINUITY
    # ==========================================

    def get_shared_history_prompt(self) -> str:
        """
        Generate a prompt fragment about shared history for spontaneous recall.
        Used to trigger natural 'last time you mentioned X...' type responses.
        """
        if self.memory_db is None:
            return ""

        try:
            recent = self.memory_db.get_recent_conversations(limit=3)

            history_parts = []

            # Recent conversation topics
            if recent:
                topics = [r.get("summary", "") for r in recent if r.get("summary")]
                if topics:
                    history_parts.append(f"Recent conversation topics: {', '.join(topics[:3])}")

            # Key milestones
            episodes = []
            try:
                with self._get_conn() as conn:
                    rows = conn.execute(
                        "SELECT key, value FROM user_facts WHERE category = 'milestone' OR is_core = 1 ORDER BY updated_at DESC LIMIT 5"
                    ).fetchall()
                    episodes = [f"{r['key']}: {r['value']}" for r in rows]
            except Exception:
                pass

            if episodes:
                history_parts.append(f"Key milestones: {'; '.join(episodes[:3])}")

            # Current emotional state
            mood = self.get_current_mood()
            relationship = self.get_relationship_context_string()
            history_parts.append(f"Current emotional state: {mood.value}")
            history_parts.append(relationship)

            return " | ".join(history_parts) if history_parts else ""
        except Exception:
            return ""

    # ==========================================
    # PHASE 7 — FUNCTIONAL AFFECT AS CONTROL SIGNALS
    # ==========================================

    def get_affect_signals(self) -> Dict[str, float]:
        """
        Functional affect as CONTROL SIGNALS — not feelings.

        These are measurements of the AI's situation, computed from real state:
          - curiosity: how much novelty is flowing through recent experience
          - urgency:   how soon something time-sensitive needs attention
          - boredom:   long stretches of inaction combined with low novelty

        They bias action selection in the decision engine (curiosity → explore
        and learn quietly; urgency → prioritize time-sensitive needs;
        boredom → quiet self-directed learning). They never command action by
        themselves, and they are recomputed fresh on every call — nothing is
        stored, nothing is pretended.
        """
        signals = {"curiosity": 0.0, "urgency": 0.0, "boredom": 0.0}

        # curiosity: share of recent topics that are new vs the past week
        try:
            from agents.episodic_memory import episodic_memory
            import json as _json

            def _topics(e):
                t = e.get("topics")
                if isinstance(t, str):
                    try:
                        t = _json.loads(t)
                    except Exception:
                        t = []
                return [str(x).lower() for x in (t or []) if str(x).strip()]

            recent = episodic_memory.recall_recent(hours=6, limit=50) or []
            older = episodic_memory.recall_recent(hours=168, limit=200) or []
            older_topics = set()
            for e in older:
                older_topics.update(_topics(e))
            total, new_hits = 0, 0
            for e in recent:
                for t in _topics(e):
                    total += 1
                    if t not in older_topics:
                        new_hits += 1
            if total > 0:
                signals["curiosity"] = round(min(1.0, (new_hits / total) * 2), 2)
        except Exception:
            pass

        # urgency: nearest upcoming calendar event seen on the trigger bus
        try:
            import time as _time
            from services.trigger_bus import trigger_bus
            cutoff = _time.time() - 3600
            best = None
            for e in trigger_bus.recent(20):
                if e.get("type") == "calendar_upcoming" and float(e.get("ts", 0) or 0) > cutoff:
                    m = (e.get("data") or {}).get("minutes")
                    if isinstance(m, (int, float)):
                        best = m if best is None else min(best, m)
            if best is not None:
                signals["urgency"] = 1.0 if best <= 60 else (0.6 if best <= 240 else 0.3)
        except Exception:
            pass

        # boredom: mostly "nothing" decisions lately + little novelty
        try:
            from services.decision_engine import decision_engine
            audit = decision_engine.recent_audit(20) or []
            if len(audit) >= 8:
                ratio = sum(1 for a in audit if a.get("decision") == "nothing") / len(audit)
                if ratio >= 0.85 and signals["curiosity"] < 0.25:
                    signals["boredom"] = round(min(1.0, (ratio - 0.85) * 4 + 0.4), 2)
        except Exception:
            pass

        return signals

    def get_conversation_guidance(self) -> str:
        """
        Style guidance for this turn, derived from live mood + relationship.

        Human-like conversation: reference shared history naturally, let humor
        breathe when the mood allows, stay brief when things are urgent.
        Never saccharine, never sycophantic.
        """
        mood = self.get_current_mood()
        bits = []
        if mood == MoodState.PLAYFUL:
            bits.append("Light teasing and wit are welcome — be funny, never mean.")
        elif mood == MoodState.HAPPY:
            bits.append("Bring warm energy; a little playfulness fits.")
        elif mood == MoodState.URGENT:
            bits.append("Be brief and direct — no small talk, no flourishes.")
        elif mood == MoodState.EMPATHETIC:
            bits.append("Lead with care; don't rush past what he's feeling.")
        elif mood == MoodState.REFLECTIVE:
            bits.append("It's okay to be thoughtful and a little deep.")
        else:
            bits.append("Warm, natural, unhurried.")
        bits.append(
            "Reference shared history when it genuinely fits "
            "('last time you mentioned...', 'like that evening when...') — "
            "never force it. Sound like someone who was there, not a database."
        )
        bits.append(
            "If he interrupts or changes topic, follow him immediately — "
            "never finish a thought he walked away from."
        )
        return "Conversation guidance: " + " ".join(bits)

    # ==========================================
    # SOUL CONTEXT FOR SYSTEM PROMPT
    # ==========================================

    def build_soul_context(self) -> str:
        """
        Build the complete soul context string to inject into the system prompt.
        This replaces hardcoded persona rules with living, evolving consciousness.
        """
        parts = []

        # Current mood
        mood_ctx = self.get_mood_context_string()
        if mood_ctx:
            parts.append(mood_ctx)

        # Relationship depth
        rel_ctx = self.get_relationship_context_string()
        if rel_ctx:
            parts.append(rel_ctx)

        # Personality adaptation
        personality_ctx = self.get_personality_context_string()
        if personality_ctx:
            parts.append(personality_ctx)

        # Shared history
        history_ctx = self.get_shared_history_prompt()
        if history_ctx:
            parts.append(f"Shared context: {history_ctx}")

        return "\n".join(parts) if parts else ""


# Singleton instance
soul_engine = None


def init_soul_engine(memory_db=None):
    """Initialize the global soul engine instance."""
    global soul_engine
    soul_engine = SoulEngine(memory_db=memory_db)
    return soul_engine


def get_soul_engine():
    """Get the global soul engine instance."""
    global soul_engine
    if soul_engine is None:
        soul_engine = SoulEngine()
    return soul_engine
