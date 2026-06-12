def split_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be in [0, chunk_size)")
    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    chunks: list[str] = []
    step = chunk_size - overlap
    for start in range(0, len(cleaned), step):
        chunk = cleaned[start : start + chunk_size]
        if chunk.strip():
            chunks.append(chunk)
        if start + chunk_size >= len(cleaned):
            break
    return chunks
