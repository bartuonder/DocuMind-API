import uuid
from dataclasses import dataclass
from functools import lru_cache

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from app.core.config import get_settings


@dataclass
class SearchResult:
    document_id: str
    chunk_index: int
    text: str
    score: float


class VectorStore:
    def __init__(self, url: str, collection: str, dimension: int) -> None:
        self.client = QdrantClient(url=url)
        self.collection = collection
        self.dimension = dimension

    def ensure_collection(self) -> None:
        if not self.client.collection_exists(self.collection):
            self.client.create_collection(
                collection_name=self.collection,
                vectors_config=VectorParams(size=self.dimension, distance=Distance.COSINE),
            )

    def upsert_chunks(
        self, document_id: str, chunks: list[str], vectors: list[list[float]]
    ) -> None:
        points = [
            PointStruct(
                id=str(uuid.uuid5(uuid.UUID(document_id), str(index))),
                vector=vector,
                payload={"document_id": document_id, "chunk_index": index, "text": chunk},
            )
            for index, (chunk, vector) in enumerate(zip(chunks, vectors))
        ]
        self.client.upsert(collection_name=self.collection, points=points)

    def search(self, vector: list[float], top_k: int) -> list[SearchResult]:
        hits = self.client.query_points(
            collection_name=self.collection, query=vector, limit=top_k, with_payload=True
        ).points
        return [
            SearchResult(
                document_id=hit.payload["document_id"],
                chunk_index=hit.payload["chunk_index"],
                text=hit.payload["text"],
                score=hit.score,
            )
            for hit in hits
        ]


@lru_cache
def get_vector_store() -> VectorStore:
    settings = get_settings()
    return VectorStore(
        url=settings.qdrant_url,
        collection=settings.qdrant_collection,
        dimension=settings.embedding_dimension,
    )
