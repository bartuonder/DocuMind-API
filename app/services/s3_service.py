import uuid

from app.core.aws import get_s3_client
from app.core.config import get_settings


class S3Service:
    def __init__(self) -> None:
        self.client = get_s3_client()
        self.bucket = get_settings().s3_bucket_name

    def upload_document(self, filename: str, content: bytes) -> str:
        key = f"documents/{uuid.uuid4()}/{filename}"
        self.client.put_object(Bucket=self.bucket, Key=key, Body=content)
        return key

    def download_text(self, key: str) -> str:
        response = self.client.get_object(Bucket=self.bucket, Key=key)
        return response["Body"].read().decode("utf-8")


def get_s3_service() -> S3Service:
    return S3Service()
