"""Context Window Management — summarize overflow of long conversations."""
import time
from typing import Dict, List

from services.llm_gateway import llm_gateway

MAX_CONTEXT_CHARS = 12000  # ~3k tokens of history kept raw
KEEP_RECENT = 6


class ContextWindowManager:
    """Trim/summarize old turns so 100K+ token chats stay coherent."""

    def __init__(self):
        self.summaries: List[Dict] = []

    def _approx_tokens(self, messages: List[Dict]) -> int:
        chars = sum(len(m.get("message") or m.get("text") or "") for m in messages)
        return chars // 4

    async def manage(self, messages: List[Dict]) -> Dict:
        """
        Input: ordered chat messages [{role, message}, ...].
        Returns: {messages: kept, summary: str|None, dropped: int, tokens_before/after}
        """
        if not messages:
            return {"messages": [], "summary": None, "dropped": 0, "tokens_before": 0, "tokens_after": 0}

        tokens_before = self._approx_tokens(messages)
        chars = sum(len(m.get("message") or m.get("text") or "") for m in messages)

        if chars <= MAX_CONTEXT_CHARS and len(messages) <= 40:
            return {
                "messages": messages,
                "summary": None,
                "dropped": 0,
                "tokens_before": tokens_before,
                "tokens_after": tokens_before,
            }

        keep = messages[-KEEP_RECENT:]
        overflow = messages[:-KEEP_RECENT]
        overflow_text = "\n".join(
            f"{m.get('role', '?')}: {(m.get('message') or m.get('text') or '')[:400]}"
            for m in overflow[-80:]
        )
        summary = None
        try:
            summary = await llm_gateway.generate(
                "Summarize this conversation overflow in tight bullet points "
                "(facts, decisions, open tasks). No preamble:\n" + overflow_text[:9000],
                temperature=0.3,
            )
        except Exception:
            summary = None
        if not summary:
            # deterministic fallback: first/last topics
            topics = [(m.get("message") or "")[:80] for m in overflow if m.get("role") == "user"]
            summary = "Earlier discussion: " + ("; ".join(topics[:5]) if topics else "n/a")

        self.summaries.append({"ts": time.time(), "summary": summary, "dropped": len(overflow)})
        self.summaries = self.summaries[-50:]

        managed = [{"role": "system", "message": f"[Conversation summary of {len(overflow)} earlier messages]\n{summary}"}] + keep
        return {
            "messages": managed,
            "summary": summary,
            "dropped": len(overflow),
            "tokens_before": tokens_before,
            "tokens_after": self._approx_tokens(managed),
        }

    async def compress_archive(self, older_than_days: int = 30) -> Dict:
        """Run existing MemoryCompressor (archive old sessions)."""
        try:
            from agents.memory_db import memory_db
            from services.memory_compressor import MemoryCompressor
            mc = MemoryCompressor(memory_db)
            return mc.auto_compress()
        except Exception as e:
            return {"error": str(e)}

    def get_summaries(self, limit: int = 20) -> List[Dict]:
        return list(reversed(self.summaries[-limit:]))


context_window = ContextWindowManager()
