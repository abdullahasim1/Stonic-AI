"""RAG Pipeline — document upload, chunk, embed, retrieve into chat."""
import json
import os
import re
import time
import uuid
from pathlib import Path
from typing import Dict, List, Optional

from agents.memory_db import memory_db

DATA_DIR = Path(__file__).parent.parent / "data"
CHUNK_SIZE = 800
CHUNK_OVERLAP = 150
TEXT_EXTENSIONS = {".txt", ".md", ".py", ".js", ".ts", ".json", ".csv", ".html", ".css", ".yml", ".yaml", ".sh", ".log", ".xml"}


def chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> List[str]:
    text = re.sub(r"\r\n?", "\n", text or "").strip()
    if not text:
        return []
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            nl = text.rfind("\n", start + size // 2, end)
            if nl > start:
                end = nl
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return chunks


def parse_file(filename: str, content: bytes) -> str:
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        try:
            import io
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(content))
            return "\n".join((page.extract_text() or "") for page in reader.pages)
        except ImportError:
            raise RuntimeError("pypdf not installed — pip install pypdf")
        except Exception as e:
            raise RuntimeError(f"PDF parse failed: {e}")
    if ext in TEXT_EXTENSIONS or ext == "":
        return content.decode("utf-8", errors="replace")
    # last resort: try text decode
    try:
        return content.decode("utf-8")
    except UnicodeDecodeError:
        raise RuntimeError(f"Unsupported file type: {ext or 'unknown'}")


class RAGPipeline:
    """SQLite-backed document store with embedding search."""

    def __init__(self):
        self._ensure_tables()

    def _ensure_tables(self):
        with memory_db._get_conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS documents (
                    id TEXT PRIMARY KEY,
                    filename TEXT NOT NULL,
                    doc_type TEXT DEFAULT '',
                    chunk_count INTEGER DEFAULT 0,
                    uploaded_at REAL NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS document_chunks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    doc_id TEXT NOT NULL,
                    chunk_index INTEGER NOT NULL,
                    text TEXT NOT NULL,
                    embedding TEXT
                )
            """)
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_chunks_doc ON document_chunks(doc_id)"
            )
            conn.commit()

    def ingest(self, filename: str, content: bytes) -> Dict:
        text = parse_file(filename, content)
        chunks = chunk_text(text)
        if not chunks:
            return {"success": False, "error": "No extractable text"}
        doc_id = uuid.uuid4().hex[:12]
        embeddings = memory_db._get_embeddings_batch(chunks)
        now = time.time()
        with memory_db._get_conn() as conn:
            conn.execute(
                "INSERT INTO documents (id, filename, doc_type, chunk_count, uploaded_at) VALUES (?, ?, ?, ?, ?)",
                (doc_id, filename, Path(filename).suffix.lower(), len(chunks), now),
            )
            for i, chunk in enumerate(chunks):
                emb = embeddings[i] if i < len(embeddings) else None
                conn.execute(
                    "INSERT INTO document_chunks (doc_id, chunk_index, text, embedding) VALUES (?, ?, ?, ?)",
                    (doc_id, i, chunk, json.dumps(emb) if emb else None),
                )
            conn.commit()
        return {"success": True, "doc_id": doc_id, "filename": filename, "chunks": len(chunks)}

    def search(self, query: str, top_k: int = 4) -> List[Dict]:
        if not query or not query.strip():
            return []
        q_emb = memory_db._get_embedding(query)
        results = []
        with memory_db._get_conn() as conn:
            rows = conn.execute(
                """SELECT c.text, c.embedding, c.chunk_index, d.filename, d.id as doc_id
                   FROM document_chunks c JOIN documents d ON d.id = c.doc_id"""
            ).fetchall()
            for row in rows:
                score = 0.0
                if q_emb and row["embedding"]:
                    try:
                        emb = json.loads(row["embedding"])
                        score = _cosine(q_emb, emb)
                    except Exception:
                        score = 0.0
                if score <= 0:
                    # keyword fallback
                    ql = query.lower()
                    tl = row["text"].lower()
                    hits = sum(1 for w in ql.split() if w in tl)
                    score = min(0.45, hits * 0.08)
                if score > 0.05:
                    results.append({
                        "score": round(score, 4),
                        "filename": row["filename"],
                        "doc_id": row["doc_id"],
                        "chunk_index": row["chunk_index"],
                        "text": row["text"],
                    })
        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:top_k]

    def context_block(self, query: str, top_k: int = 3) -> str:
        hits = self.search(query, top_k=top_k)
        if not hits:
            return ""
        lines = [f"  • [{h['filename']}#{h['chunk_index']}]: {h['text'][:300]}" for h in hits]
        return "[UPLOADED DOCUMENTS (RAG)]:\n" + "\n".join(lines)

    def list_documents(self) -> List[Dict]:
        with memory_db._get_conn() as conn:
            rows = conn.execute(
                "SELECT id, filename, doc_type, chunk_count, uploaded_at FROM documents ORDER BY uploaded_at DESC"
            ).fetchall()
            return [dict(r) for r in rows]

    def delete_document(self, doc_id: str) -> bool:
        with memory_db._get_conn() as conn:
            conn.execute("DELETE FROM document_chunks WHERE doc_id = ?", (doc_id,))
            cur = conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
            conn.commit()
            return cur.rowcount > 0


def _cosine(a: List[float], b: List[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = sum(x * x for x in a) ** 0.5
    nb = sum(y * y for y in b) ** 0.5
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


rag_pipeline = RAGPipeline()
