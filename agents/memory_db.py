import sqlite3
import os
import time
import json
from typing import List, Dict, Optional, Any
from pathlib import Path

# Try to import sentence_transformers for local embeddings
try:
    from sentence_transformers import SentenceTransformer
    _sentence_model = SentenceTransformer('all-MiniLM-L6-v2')
    _local_embeddings_available = True
except ImportError:
    _local_embeddings_available = False
    print("Warning: sentence-transformers not found. Semantic search will rely on Gemini API (if configured).")

# Try to import google.generativeai for Gemini embeddings
try:
    from google import genai
    # Ensure GEMINI_API_KEY is loaded via jarvis_agent's load_env()
    GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
    _gemini_client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None
    _gemini_embeddings_available = bool(_gemini_client)
except ImportError:
    _gemini_embeddings_available = False
    _gemini_client = None
    print("Warning: google.generativeai not found or API key missing. Gemini embeddings not available.")

DB_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
DB_PATH = os.path.join(DB_DIR, "jarvis_memory.db")

class MemoryDB:
    """Persistent Long-Term Memory Engine for Jarvis AI using SQLite."""

    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self._init_tables()

    def _get_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_tables(self):
        with self._get_conn() as conn:
            cursor = conn.cursor()
            # 1. Chat History Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT DEFAULT 'default',
                    role TEXT NOT NULL,
                    message TEXT NOT NULL,
                    agent TEXT DEFAULT 'JARVIS',
                    timestamp REAL NOT NULL
                )
            """)
            # 2. User Facts & Long-term Preferences
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS user_facts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    key TEXT UNIQUE NOT NULL,
                    value TEXT NOT NULL,
                    category TEXT DEFAULT 'general',
                    updated_at REAL NOT NULL,
                    embedding BLOB
                )
            """)
            # 3. Agent Task Executions
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS task_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    agent TEXT NOT NULL,
                    command TEXT NOT NULL,
                    result TEXT,
                    duration REAL,
                    timestamp REAL NOT NULL
                )
            """)
            # Ensure embedding column exists in legacy tables
            try:
                cursor.execute("ALTER TABLE user_facts ADD COLUMN embedding BLOB")
            except sqlite3.OperationalError:
                pass

            conn.commit()

            # Ensure clean slate: remove legacy hardcoded seed facts if present
            cursor.execute("""
                DELETE FROM user_facts 
                WHERE (key = 'user_name' AND value = 'Commander Abdullah')
                   OR (key = 'assistant_identity' AND value LIKE '%Commander Center%')
                   OR (key = 'operating_system' AND value = 'Ubuntu Linux (x86_64)')
            """)
            conn.commit()

    def _get_embedding(self, text: str) -> Optional[List[float]]:
        """Generate an embedding for the given text using local or Gemini models."""
        if _local_embeddings_available:
            return _sentence_model.encode(text).tolist()
        elif _gemini_embeddings_available:
            try:
                response = _gemini_client.embed_content(model="embedding-001", content=text)
                return response['embedding']
            except Exception as e:
                print(f"Gemini embedding error: {e}")
        return None

    # ---- CONVERSATION METHODS ----
    def save_message(self, role: str, message: str, agent: str = "JARVIS", session_id: str = "default"):
        with self._get_conn() as conn:
            conn.cursor().execute(
                "INSERT INTO conversations (session_id, role, message, agent, timestamp) VALUES (?, ?, ?, ?, ?)",
                (session_id, role, message, agent, time.time())
            )
            conn.commit()

    def get_recent_history(self, limit: int = 20, session_id: str = "default") -> List[Dict]:
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT role, message, agent, timestamp FROM conversations WHERE session_id = ? ORDER BY id DESC LIMIT ?",
                (session_id, limit)
            )
            rows = cursor.fetchall()
            history = [{"role": r["role"], "text": r["message"], "agent": r["agent"], "timestamp": r["timestamp"]} for r in reversed(rows)]
            return history

    def clear_history(self, session_id: str = "default"):
        with self._get_conn() as conn:
            conn.cursor().execute("DELETE FROM conversations WHERE session_id = ?", (session_id,))
            conn.commit()

    # ---- USER FACTS & PREFERENCES ----
    def save_fact(self, key: str, value: str, category: str = "general"):
        embedding = self._get_embedding(value) # Generate embedding
        with self._get_conn() as conn:
            conn.cursor().execute(
                """INSERT INTO user_facts (key, value, category, updated_at, embedding)
                   VALUES (?, ?, ?, ?, ?)
                   ON CONFLICT(key) DO UPDATE SET value = excluded.value, category = excluded.category, updated_at = excluded.updated_at, embedding = excluded.embedding""",
                (key.strip().lower(), value.strip(), category, time.time(), json.dumps(embedding) if embedding else None)
            )
            conn.commit()

    def get_fact(self, key: str) -> Optional[str]:
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT value FROM user_facts WHERE key = ?", (key.strip().lower(),))
            row = cursor.fetchone()
            return row["value"] if row else None

    def get_all_facts(self) -> List[Dict]:
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT key, value, category, updated_at FROM user_facts ORDER BY updated_at DESC")
            return [dict(r) for r in cursor.fetchall()]

    def delete_fact(self, key: str) -> bool:
        """Delete a specific learned fact by key."""
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM user_facts WHERE key = ?", (key.strip().lower(),))
            conn.commit()
            return cursor.rowcount > 0

    def clear_all_facts(self, category: Optional[str] = None):
        """Clear all facts or all facts in a category."""
        with self._get_conn() as conn:
            cursor = conn.cursor()
            if category:
                cursor.execute("DELETE FROM user_facts WHERE category = ?", (category.strip().lower(),))
            else:
                cursor.execute("DELETE FROM user_facts")
            conn.commit()

    def get_formatted_user_profile(self) -> str:
        """Return human-readable categorized summary of learned facts about user for LLM context."""
        facts = self.get_all_facts()
        if not facts:
            return "No prior user profile learned yet. You are meeting the user fresh; learn who they are organically through conversation!"

        categories = {}
        for f in facts:
            cat = (f.get("category") or "general").capitalize()
            categories.setdefault(cat, []).append(f"{f['key']}: {f['value']}")

        lines = []
        for cat, items in categories.items():
            lines.append(f"[{cat}]")
            for item in items:
                lines.append(f"  • {item}")
        return "\n".join(lines)

    def search_facts(self, query: str, top_k: int = 3) -> List[Dict]:
        """Search facts using semantic similarity or keyword fallback."""
        query_embedding = self._get_embedding(query)

        if query_embedding:
            # Semantic search using cosine similarity
            with self._get_conn() as conn:
                cursor = conn.cursor()
                # SQLite doesn't have native vector functions, so we fetch all and calculate manually
                cursor.execute("SELECT key, value, embedding FROM user_facts WHERE embedding IS NOT NULL")
                all_facts = []
                for row in cursor.fetchall():
                    stored_embedding_str = row["embedding"]
                    if stored_embedding_str:
                        stored_embedding = json.loads(stored_embedding_str)
                        # Calculate cosine similarity
                        similarity = self._cosine_similarity(query_embedding, stored_embedding)
                        all_facts.append({"key": row["key"], "value": row["value"], "similarity": similarity})

                all_facts.sort(key=lambda x: x["similarity"], reverse=True)
                return [{"key": f["key"], "value": f["value"]} for f in all_facts[:top_k]]
        else:
            # Fallback to keyword search if embeddings are not available
            with self._get_conn() as conn:
                cursor = conn.cursor()
                like_query = f"%{query.strip().lower()}%"
                cursor.execute("SELECT key, value FROM user_facts WHERE key LIKE ? OR value LIKE ?", (like_query, like_query))
                return [dict(r) for r in cursor.fetchall()]

    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """Calculate cosine similarity between two vectors."""
        if not vec1 or not vec2 or len(vec1) != len(vec2):
            return 0.0
        dot_product = sum(v1 * v2 for v1, v2 in zip(vec1, vec2))
        magnitude1 = sum(v1 * v1 for v1 in vec1)**0.5
        magnitude2 = sum(v2 * v2 for v2 in vec2)**0.5
        if magnitude1 == 0 or magnitude2 == 0:
            return 0.0
        return dot_product / (magnitude1 * magnitude2)

    # ---- TASK LOGGING ----
    def log_task(self, agent: str, command: str, result: str, duration: float):
        with self._get_conn() as conn:
            conn.cursor().execute(
                "INSERT INTO task_history (agent, command, result, duration, timestamp) VALUES (?, ?, ?, ?, ?)",
                (agent, command, result, duration, time.time())
            )
            conn.commit()

    def get_task_history(self, limit: int = 30) -> List[Dict]:
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT agent, command, result, duration, timestamp FROM task_history ORDER BY id DESC LIMIT ?", (limit,))
            return [dict(r) for r in cursor.fetchall()]

# Singleton instance
memory_db = MemoryDB()

