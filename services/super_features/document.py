# Document Summarizer Feature
from typing import Dict
from services.super_features.base import get_db

class DocSummarizer:
    async def summarize(self, text: str) -> Dict:
        try:
            words = text.split()
            word_count = len(words)
            sentences = text.split('.')
            summary = '. '.join(sentences[:3]) + '.' if len(sentences) > 3 else text
            conn = get_db()
            c = conn.cursor()
            c.execute("INSERT INTO doc_summaries (original_text, summary, word_count) VALUES (?, ?, ?)",
                      (text[:1000], summary, word_count))
            conn.commit()
            conn.close()
            return {"success": True, "summary": summary, "original_words": word_count, "summary_words": len(summary.split())}
        except Exception as e:
            return {"success": False, "error": str(e)}
