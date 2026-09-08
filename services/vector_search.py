"""
Vector Search Engine for Memory Brain 4.0
Provides sub-10ms semantic search using local embeddings + in-memory FAISS-like index.
Falls back to keyword search if embeddings are unavailable.
"""

import os
import json
import time
import math
from typing import List, Dict, Optional, Tuple
from pathlib import Path


class VectorSearchEngine:
    """
    Lightweight vector search engine using in-memory cosine similarity.
    No external dependencies required (sqlite-vss/FAISS optional).
    Uses pre-computed embeddings from user_facts.embedding column.
    """

    def __init__(self):
        self._index: Dict[str, List[float]] = {}
        self._metadata: Dict[str, Dict] = {}
        self._last_rebuild = 0
        self._rebuild_interval = 300  # Rebuild index every 5 minutes
        self._search_cache: Dict[str, List[Dict]] = {}
        self._cache_ttl = 60  # Cache results for 60 seconds
        self._cache_timestamps: Dict[str, float] = {}

    def build_index(self, facts: List[Dict]) -> int:
        """
        Build in-memory vector index from user_facts with embeddings.
        Returns number of indexed items.
        """
        count = 0
        self._index.clear()
        self._metadata.clear()

        for fact in facts:
            key = fact.get("key", "")
            embedding_str = fact.get("embedding")
            if key and embedding_str:
                try:
                    if isinstance(embedding_str, str):
                        embedding = json.loads(embedding_str)
                    else:
                        embedding = embedding_str

                    if embedding and len(embedding) > 0:
                        self._index[key] = embedding
                        self._metadata[key] = {
                            "value": fact.get("value", ""),
                            "category": fact.get("category", "general"),
                            "strength": fact.get("strength", 1.0),
                            "is_core": fact.get("is_core", 0)
                        }
                        count += 1
                except (json.JSONDecodeError, TypeError):
                    pass

        self._last_rebuild = time.time()
        return count

    def search(self, query_embedding: List[float], top_k: int = 5,
               category_filter: Optional[str] = None,
               min_strength: float = 0.0) -> List[Dict]:
        """
        Search the vector index using cosine similarity.
        Returns top_k results sorted by similarity score.
        """
        if not query_embedding or not self._index:
            return []

        results = []
        for key, stored_embedding in self._index.items():
            similarity = self._cosine_similarity(query_embedding, stored_embedding)

            meta = self._metadata.get(key, {})
            strength = meta.get("strength", 1.0)

            # Apply filters
            if category_filter and meta.get("category", "").lower() != category_filter.lower():
                continue
            if strength < min_strength:
                continue

            # Strength-boosted scoring (stronger memories rank higher)
            boosted_score = similarity * (0.7 + 0.3 * strength)

            results.append({
                "key": key,
                "value": meta.get("value", ""),
                "category": meta.get("category", "general"),
                "score": round(boosted_score, 4),
                "raw_similarity": round(similarity, 4),
                "strength": strength
            })

        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:top_k]

    def search_cached(self, query_key: str, query_embedding: List[float],
                      top_k: int = 5) -> List[Dict]:
        """
        Cached search for frequently repeated queries.
        """
        now = time.time()
        if query_key in self._search_cache:
            cache_time = self._cache_timestamps.get(query_key, 0)
            if now - cache_time < self._cache_ttl:
                return self._search_cache[query_key]

        results = self.search(query_embedding, top_k=top_k)
        self._search_cache[query_key] = results
        self._cache_timestamps[query_key] = now

        # Prune cache if too large
        if len(self._search_cache) > 500:
            oldest_keys = sorted(self._cache_timestamps, key=self._cache_timestamps.get)[:200]
            for k in oldest_keys:
                self._search_cache.pop(k, None)
                self._cache_timestamps.pop(k, None)

        return results

    @staticmethod
    def _cosine_similarity(vec1: List[float], vec2: List[float]) -> float:
        """Fast cosine similarity calculation."""
        if not vec1 or not vec2 or len(vec1) != len(vec2):
            return 0.0

        dot_product = sum(a * b for a, b in zip(vec1, vec2))
        mag1 = math.sqrt(sum(a * a for a in vec1))
        mag2 = math.sqrt(sum(b * b for b in vec2))

        if mag1 == 0 or mag2 == 0:
            return 0.0

        return dot_product / (mag1 * mag2)

    def needs_rebuild(self) -> bool:
        """Check if the index needs to be refreshed."""
        return (time.time() - self._last_rebuild) > self._rebuild_interval

    def get_stats(self) -> Dict:
        """Return index statistics."""
        return {
            "indexed_facts": len(self._index),
            "cache_size": len(self._search_cache),
            "last_rebuild": self._last_rebuild,
            "rebuild_age_seconds": round(time.time() - self._last_rebuild, 1)
        }

    def clear_cache(self):
        """Clear search cache."""
        self._search_cache.clear()
        self._cache_timestamps.clear()


class HybridSearchEngine:
    """
    Hybrid search combining vector similarity + keyword matching + graph traversal.
    Best of all worlds for maximum recall accuracy.
    """

    def __init__(self, memory_db):
        self.memory_db = memory_db
        self.vector_engine = VectorSearchEngine()
        self._initialized = False

    def _ensure_index(self):
        """Lazy-initialize the vector index from database."""
        if not self._initialized or self.vector_engine.needs_rebuild():
            try:
                from agents.memory_db import memory_db as mdb
                all_facts = mdb.get_all_facts()
                # Only index facts with embeddings
                facts_with_embeddings = []
                with mdb._get_conn() as conn:
                    cursor = conn.cursor()
                    cursor.execute("SELECT key, value, category, strength, is_core, embedding FROM user_facts WHERE embedding IS NOT NULL")
                    for row in cursor.fetchall():
                        facts_with_embeddings.append({
                            "key": row["key"],
                            "value": row["value"],
                            "category": row["category"],
                            "strength": row["strength"],
                            "is_core": row["is_core"],
                            "embedding": row["embedding"]
                        })

                self.vector_engine.build_index(facts_with_embeddings)
                self._initialized = True
            except Exception as e:
                print(f"Vector index build note: {e}")

    def search(self, query: str, query_embedding: Optional[List[float]] = None,
               top_k: int = 5, use_graph: bool = True) -> List[Dict]:
        """
        Hybrid search combining:
        1. Vector similarity (if embeddings available)
        2. Keyword matching (always available)
        3. Graph traversal (if use_graph=True)
        """
        self._ensure_index()

        all_results = {}
        seen_keys = set()

        # 1. Vector search
        if query_embedding:
            vector_results = self.vector_engine.search(query_embedding, top_k=top_k * 2)
            for r in vector_results:
                key = r["key"]
                if key not in seen_keys:
                    seen_keys.add(key)
                    all_results[key] = {**r, "source": "vector"}

        # 2. Keyword search (always as fallback/supplement)
        keyword_results = self.memory_db.search_facts(query, top_k=top_k * 2)
        for r in keyword_results:
            key = r["key"]
            if key not in seen_keys:
                seen_keys.add(key)
                all_results[key] = {
                    "key": key,
                    "value": r.get("value", ""),
                    "category": "general",
                    "score": 0.5,
                    "source": "keyword"
                }
            elif key in all_results and all_results[key].get("score", 0) < 0.5:
                all_results[key]["score"] = 0.5
                all_results[key]["source"] = "vector+keyword"

        # 3. Graph traversal for associative connections
        if use_graph:
            for key in list(seen_keys)[:3]:
                try:
                    connected = self.memory_db.get_connected_entities(key)
                    for conn in connected:
                        linked = conn.get("linked_entity", "")
                        if linked and linked not in seen_keys:
                            fact_record = self.memory_db.get_fact_record(linked)
                            if fact_record:
                                seen_keys.add(linked)
                                all_results[linked] = {
                                    "key": linked,
                                    "value": fact_record.get("value", ""),
                                    "category": fact_record.get("category", "general"),
                                    "score": 0.3,
                                    "relation": conn.get("relation_type", ""),
                                    "source": "graph"
                                }
                except Exception:
                    pass

        # Sort by score
        results = sorted(all_results.values(), key=lambda x: x.get("score", 0), reverse=True)
        return results[:top_k]

    def get_stats(self) -> Dict:
        """Return hybrid search statistics."""
        return {
            "vector_index": self.vector_engine.get_stats(),
            "initialized": self._initialized
        }


# Singleton instances
vector_search_engine = VectorSearchEngine()
hybrid_search_engine = None  # Initialized lazily with memory_db


def get_hybrid_search():
    """Get or initialize the hybrid search engine."""
    global hybrid_search_engine
    if hybrid_search_engine is None:
        from agents.memory_db import memory_db
        hybrid_search_engine = HybridSearchEngine(memory_db)
    return hybrid_search_engine
