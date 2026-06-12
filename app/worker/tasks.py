import uuid

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.ml.embeddings import get_embedding_model
from app.models.document import Document, DocumentStatus
from app.services.chunking import split_text
from app.services.s3_service import S3Service
from app.services.vector_store import get_vector_store
from app.worker.celery_app import celery_app


@celery_app.task(name="documents.process", bind=True, max_retries=3, default_retry_delay=30)
def process_document(self, document_id: str, s3_key: str) -> dict:
    settings = get_settings()
    db = SessionLocal()
    try:
        document = db.get(Document, uuid.UUID(document_id))
        if document is None:
            return {"document_id": document_id, "status": "not_found"}

        document.status = DocumentStatus.PROCESSING
        db.commit()

        text = S3Service().download_text(s3_key)
        chunks = split_text(text, settings.chunk_size, settings.chunk_overlap)
        if not chunks:
            raise ValueError("document produced no chunks")

        vectors = get_embedding_model().encode(chunks)
        vector_store = get_vector_store()
        vector_store.ensure_collection()
        vector_store.upsert_chunks(document_id, chunks, vectors)

        document.status = DocumentStatus.COMPLETED
        document.chunk_count = len(chunks)
        db.commit()
        return {"document_id": document_id, "status": "completed", "chunks": len(chunks)}
    except Exception as exc:
        db.rollback()
        document = db.get(Document, uuid.UUID(document_id))
        if document is not None:
            document.status = DocumentStatus.FAILED
            document.error_message = str(exc)[:2000]
            db.commit()
        raise self.retry(exc=exc)
    finally:
        db.close()
