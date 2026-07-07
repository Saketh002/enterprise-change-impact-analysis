"""Enterprise document index (RAG) backing the Confluence/SharePoint MCP servers."""
import json
import threading
from pathlib import Path

from app.core.config import Settings, settings as default_settings
from app.rag.vector_store import create_vector_store

DATA_PATH = Path(__file__).resolve().parents[2] / "data" / "seed_docs.json"


def load_seed_documents() -> list[dict]:
    return json.loads(DATA_PATH.read_text())


class DocumentIndex:
    def __init__(self, settings: Settings, source_filter: str | None = None) -> None:
        self.store = create_vector_store(settings)
        self.source_filter = source_filter
        self.store.upsert(load_seed_documents())

    def search(self, query: str, limit: int = 4) -> list[dict]:
        hits = self.store.search(query, limit=limit * 2 if self.source_filter else limit)
        if self.source_filter:
            hits = [hit for hit in hits if hit.get("source") == self.source_filter][:limit]
        return [
            {
                "source": hit.get("source", "unknown"),
                "title": hit.get("title", "Untitled"),
                "snippet": hit.get("content", "")[:280],
                "confidence": round(hit.get("score", 0.5), 3),
            }
            for hit in hits
        ]


_default_index: DocumentIndex | None = None
_lock = threading.Lock()


def get_default_index() -> DocumentIndex:
    global _default_index
    with _lock:
        if _default_index is None:
            _default_index = DocumentIndex(default_settings)
        return _default_index
