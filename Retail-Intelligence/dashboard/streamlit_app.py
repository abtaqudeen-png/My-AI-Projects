import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st

from dashboard.services.knowledge_base_service import (
    initialize_knowledge_base,
)

from pages.assistant import render_assistant

# --------------------------------------------------
# Application paths
# --------------------------------------------------

DASHBOARD_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = DASHBOARD_DIR.parent

if str(DASHBOARD_DIR) not in sys.path:
    sys.path.insert(0, str(DASHBOARD_DIR))


# --------------------------------------------------
# Imports
# --------------------------------------------------

from utils.translations import (
    initialize_language,
    get_language,
    get_direction,
    apply_direction,
    t,
)

from components.sidebar import render_sidebar

from pages.home import render_home
from pages.forecasts import render_forecasts
from pages.performance import render_performance


# --------------------------------------------------
# Page configuration
# --------------------------------------------------

st.set_page_config(
    page_title="Retail Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


# --------------------------------------------------
# Load application styles
# --------------------------------------------------

def load_css():
    """Load the main application stylesheet."""

    css_path = DASHBOARD_DIR / "assets" / "styles" / "main.css"

    if css_path.exists():
        css = css_path.read_text(encoding="utf-8")

        st.markdown(
            f"<style>{css}</style>",
            unsafe_allow_html=True,
        )


# --------------------------------------------------
# Application initialization
# --------------------------------------------------
initialize_language()
load_css()
apply_direction()

# Initialize RAG knowledge base
try:
    with st.spinner("Preparing AI knowledge base..."):
        rag_status = initialize_knowledge_base()

    if rag_status["status"] == "success":
        st.sidebar.success(
            f"Knowledge base ready: {rag_status['total_chunks']} chunks"
        )
    elif rag_status["status"] == "empty":
        st.sidebar.warning("No knowledge documents found.")

except Exception as error:
    st.sidebar.warning(
        f"Knowledge base initialization failed: {error}"
    )
# --------------------------------------------------
# Sidebar navigation
# --------------------------------------------------

selected_page = render_sidebar()


# --------------------------------------------------
# Page routing
# --------------------------------------------------


def render_page(page: str):
    """Route the selected sidebar page to its renderer."""

    if page == "home":
        render_home()

    elif page == "forecasts":
        render_forecasts()

    elif page == "performance":
        render_performance()

    elif page == "assistant":
        render_assistant()

    else:
        page_titles = {
            "overview": "navigation.overview",
            "about": "navigation.about",
        }

        title_key = page_titles.get(page)

        if title_key:
            st.title(t(title_key))
            st.info(t("common.coming_soon"))


# --------------------------------------------------
# Run selected page
# --------------------------------------------------

render_page(selected_page)
