"""Centralized localization engine for Retail Intelligence."""

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

import streamlit as st


DASHBOARD_DIR = Path(__file__).resolve().parents[1]
LOCALES_DIR = DASHBOARD_DIR / "locales"

SUPPORTED_LANGUAGES = ("ar", "en")
DEFAULT_LANGUAGE = "ar"


@lru_cache(maxsize=2)
def load_translations(language: str) -> dict[str, Any]:
    """Load and cache a language dictionary."""
    if language not in SUPPORTED_LANGUAGES:
        raise ValueError(f"Unsupported language: {language}")

    file_path = LOCALES_DIR / f"{language}.json"

    if not file_path.exists():
        raise FileNotFoundError(
            f"Translation file not found: {file_path}"
        )

    with file_path.open("r", encoding="utf-8-sig") as file:
        return json.load(file)


def initialize_language() -> str:
    """Initialize the language in Streamlit session state."""
    if "language" not in st.session_state:
        st.session_state.language = DEFAULT_LANGUAGE

    if st.session_state.language not in SUPPORTED_LANGUAGES:
        st.session_state.language = DEFAULT_LANGUAGE

    return st.session_state.language


def set_language(language: str) -> None:
    """Update the selected interface language."""
    if language not in SUPPORTED_LANGUAGES:
        raise ValueError(f"Unsupported language: {language}")

    st.session_state.language = language


def get_language() -> str:
    """Return the currently selected language."""
    return initialize_language()


def get_direction(language: str | None = None) -> str:
    """Return the text direction for a language."""
    language = language or get_language()
    return "rtl" if language == "ar" else "ltr"


def t(key: str, **kwargs: Any) -> str:
    """
    Translate a dotted key.

    Example:
        t("home.title")
        t("common.days")
    """
    language = get_language()
    translations = load_translations(language)

    value: Any = translations

    for part in key.split("."):
        if not isinstance(value, dict) or part not in value:
            raise KeyError(
                f"Missing translation key '{key}' in language '{language}'"
            )
        value = value[part]

    if not isinstance(value, str):
        raise TypeError(
            f"Translation '{key}' must resolve to a string."
        )

    return value.format(**kwargs) if kwargs else value


def apply_direction() -> None:
    """Apply RTL/LTR layout rules to the Streamlit interface."""
    direction = get_direction()

    if direction == "rtl":
        css = """
        <style>
        .stApp,
        [data-testid="stAppViewContainer"],
        [data-testid="stSidebar"],
        [data-testid="stHeader"] {
            direction: rtl;
            text-align: right;
        }

        [data-testid="stSidebar"] {
            border-right: none;
            border-left: 1px solid rgba(148, 163, 184, 0.15);
        }

        [data-testid="stMarkdownContainer"],
        [data-testid="stWidgetLabel"],
        .stText,
        .ri-card,
        .ri-page-header {
            direction: rtl;
            text-align: right;
        }

        .stSelectbox label,
        .stDateInput label,
        .stTextInput label {
            text-align: right;
        }
        </style>
        """
    else:
        css = """
        <style>
        .stApp,
        [data-testid="stAppViewContainer"],
        [data-testid="stSidebar"],
        [data-testid="stHeader"] {
            direction: ltr;
            text-align: left;
        }

        [data-testid="stSidebar"] {
            border-left: none;
            border-right: 1px solid rgba(148, 163, 184, 0.15);
        }

        [data-testid="stMarkdownContainer"],
        [data-testid="stWidgetLabel"],
        .stText,
        .ri-card,
        .ri-page-header {
            direction: ltr;
            text-align: left;
        }
        </style>
        """

    st.markdown(css, unsafe_allow_html=True)


def validate_translation_parity() -> dict[str, list[str]]:
    """Compare nested translation keys between Arabic and English."""
    arabic = load_translations("ar")
    english = load_translations("en")

    def collect_keys(data: dict, prefix: str = "") -> set[str]:
        keys = set()

        for key, value in data.items():
            full_key = f"{prefix}.{key}" if prefix else key

            if isinstance(value, dict):
                keys.update(collect_keys(value, full_key))
            else:
                keys.add(full_key)

        return keys

    ar_keys = collect_keys(arabic)
    en_keys = collect_keys(english)

    return {
        "missing_in_arabic": sorted(en_keys - ar_keys),
        "missing_in_english": sorted(ar_keys - en_keys),
    }
