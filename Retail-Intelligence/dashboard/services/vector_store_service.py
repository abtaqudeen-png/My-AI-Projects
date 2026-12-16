from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

from dashboard.utils.paths import VECTOR_STORE_DIR


EMBEDDING_MODEL_NAME = (
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
EMBEDDING_CACHE_DIR = PROJECT_ROOT / ".embedding_cache"

# Existing collection: keep it unchanged.
COLLECTION_NAME = "retail_knowledge"

# New collection for Arabic-English separated chunks.
BILINGUAL_COLLECTION_NAME = "retail_knowledge_bilingual"

TEST_COLLECTION_NAME = "retail_rag_test"

_model = None
_client = None
_collections = {}


def get_embedding_model():
    """Load the multilingual embedding model once."""

    global _model

    if _model is None:
        _model = SentenceTransformer(
            EMBEDDING_MODEL_NAME,
            cache_folder=str(EMBEDDING_CACHE_DIR),
        )

    return _model


def get_collection(collection_name: str = COLLECTION_NAME):
    """Get or create a persistent ChromaDB collection."""

    global _client, _collections

    if _client is None:
        VECTOR_STORE_DIR.mkdir(parents=True, exist_ok=True)

        _client = chromadb.PersistentClient(
            path=str(VECTOR_STORE_DIR)
        )

    if collection_name not in _collections:
        _collections[collection_name] = (
            _client.get_or_create_collection(
                name=collection_name,
                metadata={"hnsw:space": "cosine"},
            )
        )

    return _collections[collection_name]


def add_chunks(
    chunks: list[dict],
    collection_name: str = COLLECTION_NAME,
) -> int:
    """Generate embeddings and store document chunks."""

    if not chunks:
        return 0

    model = get_embedding_model()
    collection = get_collection(collection_name)

    texts = [chunk["text"] for chunk in chunks]

    embeddings = model.encode(
        texts,
        normalize_embeddings=True,
        show_progress_bar=False,
    ).tolist()

    ids = [
        (
            f"{chunk['document_id']}_"
            f"{chunk['page_number']}_"
            f"{chunk['chunk_index']}"
        )
        for chunk in chunks
    ]

    metadatas = [
        {
            "document_id": chunk["document_id"],
            "source_file": chunk["source_file"],
            "page_number": chunk["page_number"],
            "chunk_index": chunk["chunk_index"],
            "language": chunk.get("language", "unknown"),
        }
        for chunk in chunks
    ]

    collection.upsert(
        ids=ids,
        embeddings=embeddings,
        documents=texts,
        metadatas=metadatas,
    )

    return len(chunks)


def search_chunks(
    query: str,
    n_results: int = 5,
    collection_name: str = COLLECTION_NAME,
    language: str | None = None,
) -> list[dict]:
    """Search document chunks, optionally filtering by language."""

    if not query or not query.strip():
        return []

    collection = get_collection(collection_name)

    total_count = collection.count()

    if total_count == 0:
        return []

    model = get_embedding_model()

    query_embedding = model.encode(
        [query],
        normalize_embeddings=True,
    ).tolist()

    query_arguments = {
        "query_embeddings": query_embedding,
        "n_results": min(n_results, total_count),
        "include": [
            "documents",
            "metadatas",
            "distances",
        ],
    }

    if language in ("ar", "en"):
        query_arguments["where"] = {
            "language": language
        }

    results = collection.query(**query_arguments)

    matches = []

    if not results["documents"] or not results["documents"][0]:
        return []

    for index, text in enumerate(results["documents"][0]):

        metadata = results["metadatas"][0][index]

        matches.append({
            "text": text,
            "source_file": metadata["source_file"],
            "page_number": metadata["page_number"],
            "document_id": metadata["document_id"],
            "chunk_index": metadata["chunk_index"],
            "language": metadata.get("language", "unknown"),
            "distance": results["distances"][0][index],
        })

    return matches