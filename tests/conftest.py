import uuid
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

import app.main
from app.api.dependencies import get_query_cache, get_rag_service, get_s3_service
from app.core.database import get_db
from app.models.document import Document, DocumentStatus
from app.schemas.query import QueryResponse, SourceChunk


class FakeSession:
    def __init__(self) -> None:
        self.storage: dict[uuid.UUID, Document] = {}

    def add(self, instance: Document) -> None:
        if instance.id is None:
            instance.id = uuid.uuid4()
        self.storage[instance.id] = instance

    def commit(self) -> None:
        pass

    def refresh(self, instance: Document) -> None:
        instance.status = instance.status or DocumentStatus.PENDING
        instance.chunk_count = instance.chunk_count or 0
        instance.error_message = None
        instance.created_at = datetime.now(timezone.utc)
        instance.updated_at = datetime.now(timezone.utc)

    def get(self, model: type[Document], key: uuid.UUID) -> Document | None:
        return self.storage.get(key)

    def close(self) -> None:
        pass


class FakeS3Service:
    def upload_document(self, filename: str, content: bytes) -> str:
        return f"documents/test/{filename}"


class FakeQueryCache:
    def __init__(self) -> None:
        self.storage: dict[tuple[str, int], dict] = {}

    def get(self, question: str, top_k: int) -> dict | None:
        return self.storage.get((question, top_k))

    def set(self, question: str, top_k: int, payload: dict) -> None:
        self.storage[(question, top_k)] = payload


class FakeRAGService:
    def answer(self, question: str, top_k: int) -> QueryResponse:
        return QueryResponse(
            answer="test answer",
            sources=[
                SourceChunk(
                    document_id=uuid.uuid4(), chunk_index=0, text="context", score=0.9
                )
            ],
            cached=False,
        )


class FakeTask:
    id = "fake-task-id"


class FakeVectorStore:
    def ensure_collection(self) -> None:
        pass


@pytest.fixture
def fake_session() -> FakeSession:
    return FakeSession()


@pytest.fixture
def fake_cache() -> FakeQueryCache:
    return FakeQueryCache()


@pytest.fixture
def client(monkeypatch, fake_session, fake_cache) -> TestClient:
    monkeypatch.setattr(app.main, "get_vector_store", lambda: FakeVectorStore())
    monkeypatch.setattr(
        "app.api.routers.documents.process_document.delay",
        lambda *args, **kwargs: FakeTask(),
    )
    application = app.main.create_app()
    application.dependency_overrides[get_db] = lambda: fake_session
    application.dependency_overrides[get_s3_service] = lambda: FakeS3Service()
    application.dependency_overrides[get_query_cache] = lambda: fake_cache
    application.dependency_overrides[get_rag_service] = lambda: FakeRAGService()
    with TestClient(application) as test_client:
        yield test_client
