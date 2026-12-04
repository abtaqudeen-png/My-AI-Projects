"""Reusable page header component."""

import streamlit as st
from utils.translations import t


def render_header(
    title_key: str,
    description_key: str,
    eyebrow_key: str | None = None,
) -> None:
    """Render a consistent page header."""
    eyebrow = (
        f'<div class="ri-eyebrow">{t(eyebrow_key)}</div>'
        if eyebrow_key
        else ""
    )

    st.markdown(
        f"""
        <div class="ri-page-header">
            <div>
                {eyebrow}
                <div class="ri-page-title">{t(title_key)}</div>
                <div class="ri-page-description">
                    {t(description_key)}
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
