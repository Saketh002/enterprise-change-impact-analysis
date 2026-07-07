"""Vector store abstraction: Qdrant when reachable, in-memory otherwise."""
import logging
import uuid

from app.core.config import Settings
from app.rag.embeddings import HashingEmbedder

logger = logging.getLogger(__name__)


class InMemoryVectorStore:
    """Cosine-similarity store used when Qdrant is not available."""

    kind = "in-memory"

    def __init__(self, embedder: HashingEmbedder) -> None:
        self.embedder = embedder
        self._records: list[dict] = []

    def upsert(self, documents: list[dict]) -> None:
        known = {record["payload"]["id"] for record in self._records}
        for document in documents:
            if document["id"] in known:
                continue
            text = f"{document['title']}\n{document['content']}"
            self._records.append({"vector": self.embedder.embed(text), "payload": document})

    def search(self, query: str, limit: int = 4) -> list[dict]:
        query_vector = self.embedder.embed(query)
        scored = [
            (
                sum(a * b for a, b in zip(query_vector, record["vector"])),
                record["payload"],
            )
            for record in self._records
        ]
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return [
            {**payload, "score": max(0.0, min(1.0, (score + 1) / 2))}
            for score, payload in scored[:limit]
            if score > 0
        ]


class QdrantVectorStore:
    kind = "qdrant"

    def __init__(self, url: str, collection: str, embedder: HashingEmbedder) -> None:
        from qdrant_client import QdrantClient
        from qdrant_client.http import models

        self.embedder = embedder
        self.collection = collection
        self.client = QdrantClient(url=url, timeout=5)
        self._models = models
        if not self.client.collection_exists(collection):
            self.client.create_collection(
                collection_name=collection,
                vectors_config=models.VectorParams(
                    size=embedder.dimensions, distance=models.Distance.COSINE
                ),
            )

    def upsert(self, documents: list[dict]) -> None:
        points = [
            self._models.PointStruct(
                id=str(uuid.uuid5(uuid.NAMESPACE_URL, document["id"])),
                vector=self.embedder.embed(f"{document['title']}\n{document['content']}"),
                payload=document,
            )
            for document in documents
        ]
        self.client.upsert(collection_name=self.collection, points=points)

    def search(self, query: str, limit: int = 4) -> list[dict]:
        hits = self.client.query_points(
            collection_name=self.collection,
            query=self.embedder.embed(query),
            limit=limit,
        ).points
        return [
            {**(hit.payload or {}), "score": max(0.0, min(1.0, float(hit.score)))}
            for hit in hits
        ]


def create_vector_store(settings: Settings):
    embedder = HashingEmbedder(settings.embedding_dimensions)
    try:
        store = QdrantVectorStore(settings.vector_store_url, settings.vector_collection, embedder)
        logger.info("Using Qdrant vector store at %s", settings.vector_store_url)
        return store
    except Exception as error:  # noqa: BLE001 - degrade to in-memory on any failure
        logger.warning("Qdrant unavailable (%s); using in-memory vector store.", error)
        return InMemoryVectorStore(embedder)
