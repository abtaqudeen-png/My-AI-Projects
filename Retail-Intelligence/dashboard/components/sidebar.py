import streamlit as st

from utils.translations import (
    initialize_language,
    get_language,
    set_language,
    t,
)


PAGES = [
    ("home", "home"),
    ("overview", "overview"),
    ("forecasts", "forecasts"),
    ("performance", "performance"),
    ("assistant", "assistant"),
    ("about", "about"),
]


def render_sidebar():
    """Render the application sidebar and return the selected page."""

    initialize_language()

    with st.sidebar:
        st.markdown(
            f"""
            <div class="sidebar-brand">
                <div class="brand-mark">RI</div>
                <div class="brand-name">{t("app.name")}</div>
                <div class="brand-subtitle">{t("app.subtitle")}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("---")
        st.markdown(f"**{t('navigation.section_main')}**")

        page_labels = {
            key: t(f"navigation.{translation_key}")
            for key, translation_key in PAGES
        }

        selected_page = st.radio(
            label=t("navigation.section_main"),
            options=[key for key, _ in PAGES],
            format_func=lambda key: page_labels[key],
            label_visibility="collapsed",
            key="ri_selected_page",
        )

        st.markdown("---")

        current_language = get_language()

        language_options = {
            "ar": "العربية",
            "en": "English",
        }

        selected_language = st.selectbox(
            t("common.language"),
            options=["ar", "en"],
            format_func=lambda lang: language_options[lang],
            index=0 if current_language == "ar" else 1,
            key="ri_language_selector",
        )

        if selected_language != current_language:
            set_language(selected_language)
            st.rerun()

        st.markdown("---")
        st.caption(t("footer.copyright"))
        st.caption(t("footer.description"))

    return selected_page
