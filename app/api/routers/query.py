from fastapi import APIRouter, Depends

from app.api.dependencies import (
    QueryCache,
    RAGService,
    get_query_cache,
    get_rag_service,
)
from app.schemas.query import QueryRequest, QueryResponse

router = APIRouter(prefix="/query", tags=["query"])


@router.post("", response_model=QueryResponse)
def query_documents(
    payload: QueryRequest,
    cache: QueryCache = Depends(get_query_cache),
    rag_service: RAGService = Depends(get_rag_service),
) -> QueryResponse:
    cached = cache.get(payload.question, payload.top_k)
    if cached is not None:
        return QueryResponse(**{**cached, "cached": True})

    response = rag_service.answer(payload.question, payload.top_k)
    cache.set(payload.question, payload.top_k, response.model_dump(mode="json"))
    return response
