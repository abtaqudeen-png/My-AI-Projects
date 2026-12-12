
from pathlib import Path
import hashlib

import pymupdf


def get_document_id(pdf_path: str | Path) -> str:
    """Generate a stable ID based on PDF content."""

    file_path = Path(pdf_path)
    return hashlib.sha256(file_path.read_bytes()).hexdigest()


def extract_pdf_pages(pdf_path: str | Path) -> list[dict]:
    """Extract PDF text while preserving source metadata."""

    file_path = Path(pdf_path)

    if not file_path.exists():
        raise FileNotFoundError(f"PDF file not found: {file_path}")

    if file_path.suffix.lower() != ".pdf":
        raise ValueError("Only PDF files are supported.")

    document_id = get_document_id(file_path)
    extracted_pages = []

    try:
        with pymupdf.open(file_path) as pdf:

            if pdf.is_encrypted:
                raise ValueError("Encrypted PDF files are not supported.")

            for page_index, page in enumerate(pdf):
                text = page.get_text("text").strip()

                if not text:
                    continue

                extracted_pages.append({
                    "document_id": document_id,
                    "source_file": file_path.name,
                    "page_number": page_index + 1,
                    "text": text,
                })

    except (ValueError, FileNotFoundError):
        raise
    except Exception as error:
        raise RuntimeError(
            f"Failed to extract PDF text: {error}"
        ) from error

    return extracted_pages
