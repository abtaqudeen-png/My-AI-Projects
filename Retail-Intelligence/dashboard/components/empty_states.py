"""Reusable empty and unavailable states."""

import html
import streamlit as st
from utils.translations import t


def render_empty_state(
    title: str,
    description: str,
    icon: str = "◈",
) -> None:
    """Display an informative empty state."""
    safe_title = html.escape(title)
    safe_description = html.escape(description)
    safe_icon = html.escape(icon)

    st.markdown(
        f"""
        <div class="ri-empty-state">
            <div class="ri-empty-icon">{safe_icon}</div>
            <div class="ri-empty-title">{safe_title}</div>
            <div class="ri-empty-description">
                {safe_description}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_not_configured() -> None:
    """Display a consistent not-configured message."""
    render_empty_state(
        title=t("common.not_configured"),
        description=t("common.no_data"),
        icon="◈",
    )


def render_demo_notice(message: str | None = None) -> None:
    """Clearly identify demo content."""
    notice = message or t("common.demo")

    st.markdown(
        f'<div class="ri-demo-notice">ⓘ {html.escape(notice)}</div>',
        unsafe_allow_html=True,
    )
