import pandas as pd
import streamlit as st

from utils.translations import t, get_language
from components.header import render_header
from components.kpi_cards import render_kpi_row
from services.sales_service import get_sales_data


def render_overview():
    """Sales overview built from the project's real historical data."""
    ar = get_language() == "ar"
    render_header(title_key="overview.title", description_key="overview.description",
                  eyebrow_key="overview.eyebrow")

    result = get_sales_data()
    if result.get("status") != "success" or result.get("data") is None:
        st.warning(t("common.no_data"))
        return

    data = result["data"].copy()
    data["date"] = pd.to_datetime(data["date"])

    render_kpi_row([
        {"label": t("overview.records"), "value": f"{len(data):,}",
         "caption": f"{data['date'].min().date()} \u2192 {data['date'].max().date()}"},
        {"label": t("home.total_sales"), "value": f"{data['sales'].sum():,.0f}"},
        {"label": t("overview.average"), "value": f"{data['sales'].mean():,.2f}"},
        {"label": t("overview.maximum"), "value": f"{data['sales'].max():,.2f}",
         "caption": str(data.loc[data["sales"].idxmax(), "date"].date())},
    ])

    st.subheader(t("overview.sales_over_time"))
    monthly = data.set_index("date")["sales"].resample("ME").sum()
    st.line_chart(monthly)

    st.subheader(t("overview.sales_by_weekday"))
    names_ar = ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"]
    names_en = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    names = names_ar if ar else names_en
    weekday = data.groupby(data["date"].dt.weekday)["sales"].mean()
    weekday.index = [names[i] for i in weekday.index]
    st.bar_chart(weekday)

    st.subheader(t("overview.daily_sales"))
    st.dataframe(data.tail(30).iloc[::-1], use_container_width=True, hide_index=True)
