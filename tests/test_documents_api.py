import io
import uuid


def test_upload_document_returns_202(client):
    response = client.post(
        "/documents",
        files={"file": ("notes.txt", io.BytesIO(b"hello world"), "text/plain")},
    )
    assert response.status_code == 202
    body = response.json()
    assert body["task_id"] == "fake-task-id"
    assert body["status"] == "pending"
    assert uuid.UUID(body["document_id"])


def test_upload_rejects_empty_file(client):
    response = client.post(
        "/documents",
        files={"file": ("empty.txt", io.BytesIO(b""), "text/plain")},
    )
    assert response.status_code == 400


def test_upload_rejects_unsupported_content_type(client):
    response = client.post(
        "/documents",
        files={"file": ("image.png", io.BytesIO(b"fake"), "image/png")},
    )
    assert response.status_code == 415


def test_get_document_status_not_found(client):
    response = client.get(f"/documents/{uuid.uuid4()}")
    assert response.status_code == 404


def test_get_document_status_after_upload(client):
    upload = client.post(
        "/documents",
        files={"file": ("notes.txt", io.BytesIO(b"hello world"), "text/plain")},
    )
    document_id = upload.json()["document_id"]
    response = client.get(f"/documents/{document_id}")
    assert response.status_code == 200
    assert response.json()["filename"] == "notes.txt"
