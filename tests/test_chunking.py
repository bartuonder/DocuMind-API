import pytest

from app.services.chunking import split_text


def test_split_text_returns_empty_for_blank_input():
    assert split_text("   ", chunk_size=100, overlap=10) == []


def test_split_text_single_chunk_when_text_fits():
    chunks = split_text("short text", chunk_size=100, overlap=10)
    assert chunks == ["short text"]


def test_split_text_respects_chunk_size():
    text = "a" * 1000
    chunks = split_text(text, chunk_size=200, overlap=50)
    assert all(len(chunk) <= 200 for chunk in chunks)


def test_split_text_overlap_preserves_content():
    text = " ".join(f"word{i}" for i in range(500))
    chunks = split_text(text, chunk_size=200, overlap=40)
    reconstructed = "".join(chunk[40:] if i > 0 else chunk for i, chunk in enumerate(chunks))
    assert "word0" in chunks[0]
    assert len(reconstructed) >= len(" ".join(text.split())) - 200


def test_split_text_rejects_invalid_overlap():
    with pytest.raises(ValueError):
        split_text("text", chunk_size=100, overlap=100)


def test_split_text_rejects_invalid_chunk_size():
    with pytest.raises(ValueError):
        split_text("text", chunk_size=0, overlap=0)
