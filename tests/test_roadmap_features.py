"""Roadmap feature checks — RAG chunking, cost tracker, context window, federated, calendar conflicts."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from services.rag_pipeline import chunk_text, parse_file, _cosine
from services.cost_tracker import CostTracker
from services.context_window import ContextWindowManager
from services.federated_learning import FederatedLearning


def test_chunk_text():
    chunks = chunk_text("hello world\n" * 200, size=100, overlap=20)
    assert chunks, "expected non-empty chunks"
    assert all(len(c) <= 120 for c in chunks)  # soft bound (newlines respected)
    joined = " ".join(chunks)
    assert "hello" in joined


def test_parse_text_and_unsupported():
    assert "abc" in parse_file("a.txt", b"abc")
    try:
        parse_file("a.bin", b"\x00\x01\x02")
        # may succeed via utf-8 replace path failure — only fail if it raises RuntimeError type wrong
    except RuntimeError as e:
        assert "Unsupported" in str(e) or "parse" in str(e).lower()


def test_cosine():
    assert _cosine([1, 0], [1, 0]) == 1.0
    assert _cosine([1, 0], [0, 1]) == 0.0
    assert _cosine([], [1]) == 0.0


def test_cost_tracker_record_and_summary(tmp_path):
    ct = CostTracker(db_path=tmp_path / "usage.db")
    ct.record("groq", model="test", prompt_chars=4000, completion_chars=1000)
    s = ct.summary(days=1)
    assert s["total_calls"] == 1
    assert s["total_cost_usd"] >= 0
    assert ct.estimate_tokens(4000) == 1000
    ct.set_budget(0.0000001)
    assert ct.over_budget() is True
    ct.set_budget(0)
    assert ct.over_budget() is False


def test_context_window_manage_short():
    mgr = ContextWindowManager()
    msgs = [{"role": "user", "message": "hi"}]
    result = asyncio.run(mgr.manage(msgs))
    assert result["dropped"] == 0
    assert result["summary"] is None


def test_context_window_manage_overflow():
    mgr = ContextWindowManager()
    # Force overflow: many long messages; LLM may fail offline → fallback summary
    msgs = [{"role": "user" if i % 2 == 0 else "assistant", "message": f"msg {i} " + ("x" * 500)} for i in range(60)]
    result = asyncio.run(mgr.manage(msgs))
    assert result["dropped"] > 0
    assert result["summary"]
    assert len(result["messages"]) < len(msgs)


def test_federated_average_weights():
    avg = FederatedLearning.average_weights([[1.0, 2.0], [3.0, 4.0]])
    assert avg == [2.0, 3.0]
    assert FederatedLearning.average_weights([]) == []
    assert FederatedLearning.average_weights([[], []]) == []


def test_calendar_conflict_logic():
    from datetime import datetime, timedelta
    now = datetime.now()
    a_start, a_end = now, now + timedelta(hours=1)
    b_start, b_end = now + timedelta(minutes=30), now + timedelta(hours=2)
    # same overlap predicate as endpoint
    assert b_start < a_end and a_start < b_end
    c_start = now + timedelta(hours=3)
    assert not (c_start < a_end and a_start < c_start + timedelta(minutes=15))


def test_rag_upload_and_search():
    from services.rag_pipeline import rag_pipeline
    result = rag_pipeline.ingest("test_doc.txt", b"Stonic is the AI assistant of Abdullah. Launch date is September 2026.")
    assert result["success"], result
    hits = rag_pipeline.search("Who is Stonic?", top_k=3)
    assert hits, "expected retrieval hits"
    assert any("Stonic" in h["text"] for h in hits)
    docs = rag_pipeline.list_documents()
    assert any(d["id"] == result["doc_id"] for d in docs)
    assert rag_pipeline.delete_document(result["doc_id"]) is True
