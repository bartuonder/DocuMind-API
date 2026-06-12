from app.ml.embeddings import EmbeddingModel, get_embedding_model
from app.ml.onnx_generator import OnnxGenerator, get_generator
from app.schemas.query import QueryResponse, SourceChunk
from app.services.vector_store import VectorStore, get_vector_store

PROMPT_TEMPLATE = (
    "You are DocuMind, an assistant that answers strictly from the provided context.\n"
    "Context:\n{context}\n\n"
    "Question: {question}\n"
    "Answer:"
)


class RAGService:
    def __init__(
        self,
        embedding_model: EmbeddingModel,
        vector_store: VectorStore,
        generator: OnnxGenerator,
    ) -> None:
        self.embedding_model = embedding_model
        self.vector_store = vector_store
        self.generator = generator

    def answer(self, question: str, top_k: int) -> QueryResponse:
        query_vector = self.embedding_model.encode_one(question)
        results = self.vector_store.search(query_vector, top_k)
        context = "\n---\n".join(result.text for result in results)
        prompt = PROMPT_TEMPLATE.format(context=context, question=question)
        answer = self.generator.generate(prompt)
        sources = [
            SourceChunk(
                document_id=result.document_id,
                chunk_index=result.chunk_index,
                text=result.text,
                score=result.score,
            )
            for result in results
        ]
        return QueryResponse(answer=answer, sources=sources, cached=False)


def get_rag_service() -> RAGService:
    return RAGService(
        embedding_model=get_embedding_model(),
        vector_store=get_vector_store(),
        generator=get_generator(),
    )
