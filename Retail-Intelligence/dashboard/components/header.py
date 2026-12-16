"""Reusable page header component."""

import html
import streamlit as st

from utils.translations import t


def render_header(
    title_key: str,
    description_key: str,
    eyebrow_key: str | None = None,
) -> None:
    """Render a polished and consistent page header."""

    eyebrow = ""

    if eyebrow_key:
        eyebrow_text = html.escape(str(t(eyebrow_key)))

        eyebrow = f"""
            <div class="ri-eyebrow">
                {eyebrow_text}
            </div>
        """

    title = html.escape(str(t(title_key)))
    description = html.escape(str(t(description_key)))

    st.markdown(
        f"""
        <div class="ri-page-header">
            <div class="ri-header-content">
                {eyebrow}

                <div class="ri-page-title">
                    {title}
                </div>

                <div class="ri-page-description">
                    {description}
                </div>
            </div>

            <div class="ri-status">
                <span class="ri-status-dot"></span>
                Retail Intelligence
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )