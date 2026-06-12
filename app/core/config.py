from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "DocuMind API"
    environment: str = "development"

    database_url: str = "postgresql+psycopg2://documind:documind@localhost:5432/documind"

    celery_broker_url: str = "amqp://documind:documind@localhost:5672//"
    celery_result_backend: str = "redis://localhost:6379/1"

    redis_url: str = "redis://localhost:6379/0"
    query_cache_ttl_seconds: int = 3600

    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    aws_region: str = "eu-central-1"
    s3_bucket_name: str = "documind-documents"
    s3_endpoint_url: str | None = None

    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "documind_chunks"

    embedding_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_dimension: int = 384

    generator_model_name: str = "Qwen/Qwen2.5-0.5B-Instruct"
    generator_onnx_path: str = "/models/generator.onnx"
    max_new_tokens: int = 256

    chunk_size: int = 800
    chunk_overlap: int = 120
    rag_top_k: int = 5

    mlflow_tracking_uri: str = "http://localhost:5000"
    mlflow_experiment_name: str = "documind-finetune"


@lru_cache
def get_settings() -> Settings:
    return Settings()
