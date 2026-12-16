import streamlit as st

from app.utils.translations import (
    initialize_language,
    is_rtl,
    t,
)
from app.components.sidebar import render_sidebar


st.set_page_config(
    page_title="Retail Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

initialize_language()

rtl = is_rtl()
direction = "rtl" if rtl else "ltr"
text_align = "right" if rtl else "left"
font = "Cairo" if rtl else "Inter"

st.markdown(
    f"""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;500;600;700&family=Inter:wght@400;500;600;700&display=swap');

        html, body, [class*="css"] {{
            font-family: {font}, Tahoma, Arial, sans-serif;
        }}

        .stApp {{
            direction: {direction};
            text-align: {text_align};
        }}

        [data-testid="stSidebar"] {{
            direction: {direction};
            text-align: {text_align};
        }}

        [data-testid="stSidebar"] * {{
            text-align: {text_align};
        }}

        [data-testid="stMetric"] {{
            direction: {direction};
            text-align: {text_align};
        }}

        h1, h2, h3, p, label {{
            text-align: {text_align};
        }}

        [data-testid="stDataFrame"],
        [data-testid="stTable"] {{
            direction: {direction};
        }}

        .block-container {{
            padding-top: 2rem;
            padding-bottom: 3rem;
        }}
    </style>
    """,
    unsafe_allow_html=True,
)

selected_page = render_sidebar()

page_titles = {
    "home": t("home"),
    "overview": t("overview"),
    "forecasts": t("forecasts"),
    "performance": t("performance"),
    "assistant": t("assistant"),
    "about": t("about"),
}

st.title("Retail Intelligence")
st.subheader(page_titles.get(selected_page, "Retail Intelligence"))
st.divider()

st.info(
    t("welcome")
    if "welcome" in st.session_state.get("translations", {})
    else "Dashboard pages are being prepared."
)
