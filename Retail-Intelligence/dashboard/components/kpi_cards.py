"""Reusable KPI cards."""

import html
import streamlit as st


def render_kpi_card(
    label: str,
    value: str = "—",
    caption: str = "",
    accent: str = "primary",
) -> None:
    """Render one KPI card without inventing unavailable values."""

    accents = {
        "primary": "#38BDF8",
        "teal": "#2DD4BF",
        "purple": "#A78BFA",
        "warning": "#FBBF24",
    }

    color = accents.get(accent, accents["primary"])

    safe_label = html.escape(str(label))
    safe_value = html.escape(str(value))
    safe_caption = html.escape(str(caption))

    st.markdown(
        f"""
        <div class="ri-card">
            <div style="
                width:34px;
                height:3px;
                border-radius:4px;
                background:{color};
                margin-bottom:18px;
            "></div>
            <div class="ri-kpi-label">{safe_label}</div>
            <div class="ri-kpi-value">{safe_value}</div>
            <div class="ri-kpi-caption">{safe_caption}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_row(items: list[dict]) -> None:
    """Render a responsive row of KPI cards."""
    columns = st.columns(len(items), gap="medium")

    for column, item in zip(columns, items):
        with column:
            render_kpi_card(
                label=item["label"],
                value=item.get("value", "—"),
                caption=item.get("caption", ""),
                accent=item.get("accent", "primary"),
            )
