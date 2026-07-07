from app.core.config import settings
from app.knowledge.documents import DocumentIndex
from app.rag.embeddings import HashingEmbedder
from app.rag.vector_store import InMemoryVectorStore


def test_hashing_embedder_is_deterministic_and_normalized() -> None:
    embedder = HashingEmbedder(384)
    a = embedder.embed("billing invoice payment")
    b = embedder.embed("billing invoice payment")
    assert a == b
    assert abs(sum(x * x for x in a) - 1.0) < 1e-6


def test_vector_search_ranks_relevant_documents_first() -> None:
    index = DocumentIndex(settings)
    hits = index.search("billing invoice refunds ledger", limit=3)
    assert hits
    assert hits[0]["title"] == "Billing Platform Solution Design"
    assert 0 <= hits[0]["confidence"] <= 1


def test_source_filter_restricts_results() -> None:
    index = DocumentIndex(settings, source_filter="sharepoint")
    hits = index.search("api integration standards", limit=3)
    assert hits
    assert all(hit["source"] == "sharepoint" for hit in hits)


def test_upsert_is_idempotent() -> None:
    store = InMemoryVectorStore(HashingEmbedder(64))
    doc = {"id": "d1", "source": "confluence", "title": "T", "content": "alpha beta"}
    store.upsert([doc])
    store.upsert([doc])
    assert len(store._records) == 1
