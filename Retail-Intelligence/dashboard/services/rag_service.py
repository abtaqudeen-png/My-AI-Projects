import re
from typing import Any

from dashboard.services.vector_store_service import (
    search_chunks,
    BILINGUAL_COLLECTION_NAME,
)


DEFAULT_COLLECTION = BILINGUAL_COLLECTION_NAME
DEFAULT_RESULTS = 7
DEFAULT_MAX_DISTANCE = 0.70


ARABIC_PATTERN = re.compile(
    r"[\u0621-\u064A\u066E-\u06D3\u0750-\u077F\u08A0-\u08FF]"
)

ENGLISH_PATTERN = re.compile(r"[A-Za-z]")


def detect_language(text: str) -> str | None:
    """Detect the dominant language of a question."""

    arabic_count = len(ARABIC_PATTERN.findall(text))
    english_count = len(ENGLISH_PATTERN.findall(text))

    if arabic_count == 0 and english_count == 0:
        return None

    if arabic_count > english_count:
        return "ar"

    if english_count > arabic_count:
        return "en"

    return "ar"


def _empty_result() -> dict[str, Any]:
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
) -> dict[str, Any]:
    """Retrieve relevant knowledge in the question's language."""

    if not isinstance(question, str) or not question.strip():
        return _empty_result()

    try:
        limit = max(1, min(int(n_results), 20))
        distance_limit = float(max_distance)

    except (TypeError, ValueError):
        return _empty_result()

    if not 0.0 <= distance_limit <= 2.0:
        return _empty_result()

    question_text = question.strip()
    question_language = detect_language(question_text)

    raw_matches = search_chunks(
        query=question_text,
        n_results=limit,
        collection_name=DEFAULT_COLLECTION,
        language=question_language,
    ) or []

    relevant_matches = []

    for match in raw_matches:

        if not isinstance(match, dict):
            continue

        try:
            distance = float(match.get("distance"))

        except (TypeError, ValueError):
            continue

        text = str(match.get("text") or "").strip()
        source_file = str(match.get("source_file") or "").strip()
        page_number = match.get("page_number")

        if (
            distance <= distance_limit
            and text
            and source_file
            and page_number is not None
        ):

            clean_match = dict(match)

            clean_match["distance"] = distance
            clean_match["source_file"] = source_file
            clean_match["page_number"] = page_number
            clean_match["text"] = text

            relevant_matches.append(clean_match)

    if not relevant_matches:
        return _empty_result()

    sources = []
    seen_sources = set()
    context_parts = []

    for match in relevant_matches:

        source_key = (
            match["source_file"],
            str(match["page_number"]),
            match.get("language", "unknown"),
        )

        if source_key not in seen_sources:

            sources.append({
                "source_file": match["source_file"],
                "page_number": match["page_number"],
                "language": match.get("language", "unknown"),
            })

            seen_sources.add(source_key)

        context_parts.append(
            f"[Source: {match['source_file']} | "
            f"Page: {match['page_number']} | "
            f"Language: {match.get('language', 'unknown')}]\n"
            f"{match['text']}"
        )

    return {
        "has_context": True,
        "context": "\n\n".join(context_parts),
        "sources": sources,
        "matches": relevant_matches,
        "query_language": question_language,
    }