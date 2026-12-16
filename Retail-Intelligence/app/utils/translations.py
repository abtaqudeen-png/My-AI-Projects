import json
import streamlit as st
from pathlib import Path

LOCALES_DIR = Path(__file__).resolve().parent.parent / "locales"


def load_translations(language: str) -> dict:
    file_name = "ar.json" if language == "ar" else "en.json"
    file_path = LOCALES_DIR / file_name

    try:
        with open(file_path, "r", encoding="utf-8-sig") as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError) as error:
        st.error(f"Translation loading error: {error}")
        return {}


def initialize_language():
    if "language" not in st.session_state:
        st.session_state.language = "ar"

    if "translations" not in st.session_state:
        st.session_state.translations = load_translations(
            st.session_state.language
        )


def set_language(language: str):
    if language not in ("ar", "en"):
        raise ValueError("Language must be 'ar' or 'en'.")

    st.session_state.language = language
    st.session_state.translations = load_translations(language)


def t(key: str) -> str:
    translations = st.session_state.get("translations", {})
    return translations.get(key, key)


def is_rtl() -> bool:
    return st.session_state.get("language", "ar") == "ar"
