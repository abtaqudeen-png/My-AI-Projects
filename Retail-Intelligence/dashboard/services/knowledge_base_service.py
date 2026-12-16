
import streamlit as st

from dashboard.utils.paths import DOCUMENTS_DIR

from dashboard.services.document_service import (
    extract_pdf_pages,
    get_document_id,
)

from dashboard.services.chunking_service import (
    create_document_chunks,
)

from dashboard.services.vector_store_service import (
    get_collection,
    add_chunks,
    BILINGUAL_COLLECTION_NAME,
)


@st.cache_resource(show_spinner=False)
def initialize_knowledge_base() -> dict:
    """
    Index PDF knowledge documents into the bilingual collection.
    Detect changed documents and avoid duplicate indexing.
    """

    DOCUMENTS_DIR.mkdir(parents=True, exist_ok=True)

    pdf_files = sorted(
        DOCUMENTS_DIR.glob("*.pdf")
    )

    if not pdf_files:
        return {
            "status": "empty",
            "documents": 0,
            "indexed_chunks": 0,
            "message": "No PDF documents found.",
        }

    collection = get_collection(
        BILINGUAL_COLLECTION_NAME
    )

    indexed_chunks = 0
    processed_documents = 0

    for pdf_path in pdf_files:

        document_id = get_document_id(pdf_path)

        existing = collection.get(
            where={"source_file": pdf_path.name},
            include=["metadatas"],
        )

        existing_metadatas = (
            existing.get("metadatas") or []
        )

        already_indexed = any(
            metadata.get("document_id") == document_id
            for metadata in existing_metadatas
        )

        if already_indexed:
            processed_documents += 1
            continue

        # Remove outdated chunks from the bilingual collection only.
        if existing.get("ids"):
            collection.delete(
                where={"source_file": pdf_path.name}
            )

        pages = extract_pdf_pages(pdf_path)

        chunks = create_document_chunks(pages)

        if chunks:
            indexed_chunks += add_chunks(
                chunks,
                collection_name=BILINGUAL_COLLECTION_NAME,
            )

        processed_documents += 1

    return {
        "status": "success",
        "documents": processed_documents,
        "indexed_chunks": indexed_chunks,
        "total_chunks": collection.count(),
        "collection": BILINGUAL_COLLECTION_NAME,
        "message": "Bilingual knowledge base initialized successfully.",
    }
