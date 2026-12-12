
import re
import unicodedata

from dashboard.services.vector_store_service import search_chunks


DEFAULT_COLLECTION = "retail_knowledge"
DEFAULT_RESULTS = 5
DEFAULT_MAX_DISTANCE = 0.70


# Arabic keywords related to Retail Intelligence.
ARABIC_DOMAIN_KEYWORDS = (
    "مبيعات",
    "المبيعات",
    "البيع",
    "الطلب",
    "تنبؤ بالطلب",
    "التنبؤ بالطلب",
    "توقع الطلب",
    "توقع المبيعات",
    "المبيعات اليومية",
    "الطلب اليومي",
    "موسمي",
    "موسمية",
    "مخزون",
    "مخازن",
    "متجر",
    "متاجر",
    "تجزئة",
    "بيانات المبيعات",
    "بيانات تاريخية",
    "تاريخية المبيعات",
    "ترويج",
    "فئات المنتجات",
    "فئة المنتجات",
    "LightGBM",
    "Baseline",
    "MAE",
    "RMSE",
    "WAPE",
    "دقة التنبؤ",
    "أداء النموذج",
    "مقاييس التقييم",
)


# English keywords related to Retail Intelligence.
ENGLISH_DOMAIN_KEYWORDS = (
    "retail",
    "sales",
    "historical sales",
    "historical sales data",
    "demand",
    "demand forecasting",
    "demand prediction",
    "inventory",
    "stock planning",
    "store sales",
    "seasonality",
    "seasonal demand",
    "promotion",
    "product family",
    "lightgbm",
    "baseline model",
    "mae",
    "rmse",
    "wape",
    "sales accuracy",
    "model performance",
    "forecast accuracy",
    "actual sales",
    "predicted sales",
)


def _normalize_text(text: str) -> str:
    """
    Normalize Arabic and English text for keyword matching.
    """

    text = unicodedata.normalize("NFKC", text)
    text = text.lower()

    # Remove Arabic diacritics and elongation.
    text = re.sub(r"[\u064B-\u065F\u0670]", "", text)
    text = text.replace("ـ", "")

    # Normalize common Arabic letter variations.
    text = (
        text.replace("أ", "ا")
        .replace("إ", "ا")
        .replace("آ", "ا")
        .replace("ى", "ي")
    )

    return " ".join(text.split())


def _is_domain_relevant(question: str) -> bool:
    """
    Check whether the question contains project-domain keywords.
    """

    normalized_question = _normalize_text(question)

    keywords = (
        ARABIC_DOMAIN_KEYWORDS
        + ENGLISH_DOMAIN_KEYWORDS
    )

    normalized_keywords = (
        _normalize_text(keyword)
        for keyword in keywords
    )

    return any(
        keyword in normalized_question
        for keyword in normalized_keywords
    )


def _empty_result() -> dict:
    """
    Return a consistent empty retrieval result.
    """

    return {
        "has_context": False,
        "context": "",
        "sources": [],
        "matches": [],
    }


def retrieve_knowledge(
    question: str,
    n_results: int = DEFAULT_RESULTS,
    max_distance: float = DEFAULT_MAX_DISTANCE,
) -> dict:
    """
    Retrieve relevant knowledge from the Retail Intelligence library.

    Process:
    1. Validate the question.
    2. Check project-domain relevance.
    3. Retrieve semantically similar chunks.
    4. Filter results using cosine distance.
    5. Preserve source filenames and page numbers.

    Lower cosine distance indicates higher similarity.
    """

    # Validate input.
    if not question or not question.strip():
        return _empty_result()

    # Reject questions outside the project domain.
    if not _is_domain_relevant(question):
        return _empty_result()

    # Retrieve relevant knowledge.
    matches = search_chunks(
        query=question,
        n_results=n_results,
        collection_name=DEFAULT_COLLECTION,
    )

    # Apply semantic distance filtering.
    relevant_matches = [
        match
        for match in matches
        if match["distance"] <= max_distance
    ]

    if not relevant_matches:
        return _empty_result()

    sources = []
    seen_sources = set()
    context_parts = []

    # Build context and preserve unique source references.
    for match in relevant_matches:

        source_key = (
            match["source_file"],
            match["page_number"],
        )

        if source_key not in seen_sources:

            sources.append({
                "source_file": match["source_file"],
                "page_number": match["page_number"],
            })

            seen_sources.add(source_key)

        context_parts.append(
            f"[Source: {match['source_file']} | "
            f"Page: {match['page_number']}]\n"
            f"{match['text']}"
        )

    context = "\n\n".join(context_parts)

    return {
        "has_context": bool(relevant_matches),
        "context": context,
        "sources": sources,
        "matches": relevant_matches,
    }
