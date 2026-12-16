import streamlit as st
from app.utils.translations import t, set_language


def render_sidebar():
    with st.sidebar:
        st.markdown("## Retail Intelligence")

        current_language = st.session_state.get("language", "ar")

        selected_language = st.selectbox(
            t("language"),
            ["ar", "en"],
            index=0 if current_language == "ar" else 1,
            format_func=lambda x: "العربية" if x == "ar" else "English",
            key="sidebar_language"
        )

        if selected_language != current_language:
            set_language(selected_language)
            st.rerun()

        st.divider()

        pages = {
            t("home"): "home",
            t("overview"): "overview",
            t("forecasts"): "forecasts",
            t("performance"): "performance",
            t("assistant"): "assistant",
            t("about"): "about"
        }

        selected_page = st.radio(
            t("navigation"),
            list(pages.keys()),
            key="main_navigation"
        )

        st.divider()

        st.caption(f"{t('model_version')}: Not connected")
        st.caption(f"{t('data_updated')}: Not available")

        st.divider()
        st.caption(t("dashboard_footer"))

        return pages[selected_page]
