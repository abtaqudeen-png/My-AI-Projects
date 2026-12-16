"""Reusable KPI cards."""

import html
import streamlit as st


def render_kpi_card(
    label: str,
    value: str = "—",
    caption: str = "",
    accent: str = "primary",
) -> None:
    """Render one polished KPI card."""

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
        <div class="ri-card ri-kpi-card">
            <div class="ri-kpi-accent"
     style="
        width: 38px;
        height: 4px;
        border-radius: 5px;
        background:{color};
        margin-bottom: 19px;
     ">
</div>

            <div class="ri-kpi-label">
                {safe_label}
            </div>

            <div class="ri-kpi-value">
                {safe_value}
            </div>

            <div class="ri-kpi-caption">
                {safe_caption}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_row(items: list[dict]) -> None:
    """Render a responsive row of KPI cards."""

    if not items:
        return

    columns = st.columns(len(items), gap="medium")

    for column, item in zip(columns, items):
        with column:
            render_kpi_card(
                label=item["label"],
                value=item.get("value", "—"),
                caption=item.get("caption", ""),
                accent=item.get("accent", "primary"),
            )