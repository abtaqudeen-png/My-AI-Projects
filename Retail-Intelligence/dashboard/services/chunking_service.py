
import re


def split_text_into_chunks(
    text: str,
    chunk_size: int = 500,
    overlap: int = 80,
) -> list[str]:
    """Split text into overlapping word-based chunks."""

    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero.")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be between 0 and chunk_size.")

    words = re.findall(r"\S+", text)

    if not words:
        return []

    chunks = []
    step = chunk_size - overlap

    for start in range(0, len(words), step):
        chunk_words = words[start:start + chunk_size]

        if not chunk_words:
            break

        chunks.append(" ".join(chunk_words))

    return chunks


def create_document_chunks(
    extracted_pages: list[dict],
    chunk_size: int = 500,
    overlap: int = 80,
) -> list[dict]:
    """Create chunks while preserving PDF source metadata."""

    all_chunks = []

    for page in extracted_pages:
        page_chunks = split_text_into_chunks(
            text=page["text"],
            chunk_size=chunk_size,
            overlap=overlap,
        )

        for chunk_index, chunk_text in enumerate(page_chunks):
            all_chunks.append({
                "document_id": page["document_id"],
                "source_file": page["source_file"],
                "page_number": page["page_number"],
                "chunk_index": chunk_index,
                "text": chunk_text,
            })

    return all_chunks
