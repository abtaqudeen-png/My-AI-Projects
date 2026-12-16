import re


ARABIC_PATTERN = re.compile(
    r"[\u0621-\u064A\u066E-\u06D3\u0750-\u077F\u08A0-\u08FF]"
)

ENGLISH_PATTERN = re.compile(r"[A-Za-z]")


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


def _detect_line_language(
    line: str,
    current_language: str | None = None,
) -> str | None:
    """Detect the dominant language in a line."""

    arabic_count = len(ARABIC_PATTERN.findall(line))
    english_count = len(ENGLISH_PATTERN.findall(line))

    if arabic_count == 0 and english_count == 0:
        return None

    if arabic_count > english_count:
        return "ar"

    if english_count > arabic_count:
        return "en"

    return current_language or "ar"


def _split_page_by_language(text: str) -> list[dict]:
    """Separate Arabic and English text while preserving line order."""

    segments = []
    current_language = None
    current_lines = []
    pending_lines = []

    for line in text.splitlines():

        detected_language = _detect_line_language(
            line,
            current_language,
        )

        if detected_language is None:

            if current_language is None:
                pending_lines.append(line)
            else:
                current_lines.append(line)

            continue

        if current_language is None:

            current_language = detected_language
            current_lines = pending_lines + [line]
            pending_lines = []

        elif detected_language == current_language:

            current_lines.append(line)

        else:

            segment_text = "\n".join(current_lines).strip()

            if segment_text:
                segments.append({
                    "language": current_language,
                    "text": segment_text,
                })

            current_language = detected_language
            current_lines = [line]

    if current_language is not None:

        segment_text = "\n".join(current_lines).strip()

        if segment_text:
            segments.append({
                "language": current_language,
                "text": segment_text,
            })

    elif pending_lines:

        segment_text = "\n".join(pending_lines).strip()

        if segment_text:
            segments.append({
                "language": "unknown",
                "text": segment_text,
            })

    return segments


def create_document_chunks(
    extracted_pages: list[dict],
    chunk_size: int = 500,
    overlap: int = 80,
) -> list[dict]:
    """Create language-aware chunks with original PDF metadata."""

    all_chunks = []

    for page in extracted_pages:

        language_segments = _split_page_by_language(
            page["text"]
        )

        chunk_index = 0

        for segment in language_segments:

            page_chunks = split_text_into_chunks(
                text=segment["text"],
                chunk_size=chunk_size,
                overlap=overlap,
            )

            for chunk_text in page_chunks:

                all_chunks.append({
                    "document_id": page["document_id"],
                    "source_file": page["source_file"],
                    "page_number": page["page_number"],
                    "chunk_index": chunk_index,
                    "language": segment["language"],
                    "text": chunk_text,
                })

                chunk_index += 1

    return all_chunks