import uuid

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.api.dependencies import S3Service, get_s3_service
from app.core.database import get_db
from app.models.document import Document, DocumentStatus
from app.schemas.document import DocumentStatusResponse, DocumentUploadResponse
from app.worker.tasks import process_document

router = APIRouter(prefix="/documents", tags=["documents"])

ALLOWED_CONTENT_TYPES = {"text/plain", "text/markdown", "application/octet-stream"}


@router.post("", response_model=DocumentUploadResponse, status_code=status.HTTP_202_ACCEPTED)
async def upload_document(
    file: UploadFile,
    db: Session = Depends(get_db),
    s3_service: S3Service = Depends(get_s3_service),
) -> DocumentUploadResponse:
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"unsupported content type: {file.content_type}",
        )
    content = await file.read()
    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="empty file")

    s3_key = s3_service.upload_document(file.filename or "document.txt", content)

    document = Document(filename=file.filename or "document.txt", s3_key=s3_key)
    db.add(document)
    db.commit()
    db.refresh(document)

    task = process_document.delay(str(document.id), s3_key)
    return DocumentUploadResponse(
        document_id=document.id, task_id=task.id, status=DocumentStatus.PENDING
    )


@router.get("/{document_id}", response_model=DocumentStatusResponse)
def get_document_status(
    document_id: uuid.UUID, db: Session = Depends(get_db)
) -> DocumentStatusResponse:
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="document not found")
    return DocumentStatusResponse.model_validate(document)
