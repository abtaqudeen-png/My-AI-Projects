
import pandas as pd
import streamlit as st

from services.forecast_service import (
    get_forecast,
    get_supported_horizons,
)
from services.family_forecast_service import get_family_forecast
from utils.translations import get_language


def render_forecasts():
    """Render total sales and family-level business forecasts."""

    is_ar = get_language() == "ar"

    # ==========================================
    # 1. Daily total sales forecast
    # ==========================================

    if is_ar:
        st.title("توقعات المبيعات")
        st.markdown(
            "توقعات المبيعات اليومية وإجمالي الطلب المتوقع "
            "حسب فئات المنتجات."
        )
        horizon_label = "الفترة المتوقعة"
        total_label = "إجمالي المبيعات المتوقعة"
        average_label = "متوسط المبيعات اليومية"
        maximum_label = "أعلى مبيعات متوقعة"
        minimum_label = "أقل مبيعات متوقعة"
        chart_title = "التوقعات اليومية"
        table_title = "تفاصيل التوقعات اليومية"
        date_label = "التاريخ"
        sales_label = "المبيعات المتوقعة"
        days_label = "اليوم في التوقع"
        model_label = "النموذج المستخدم"
        last_actual_label = "آخر تاريخ للبيانات الفعلية"
        start_label = "بداية التوقعات"
        end_label = "نهاية التوقعات"
        days_suffix = "يوماً"
        loading_message = "جارٍ إنشاء التوقعات..."
        error_title = "تعذر إنشاء التوقعات"
        source_note = (
            "هذه توقعات تاريخية تبدأ بعد آخر تاريخ متوفر في البيانات، "
            "وليست توقعات تبدأ من تاريخ اليوم."
        )
    else:
        st.title("Sales Forecasts")
        st.markdown(
            "Daily sales forecasts and expected demand "
            "across product families."
        )
        horizon_label = "Forecast horizon"
        total_label = "Total Forecasted Sales"
        average_label = "Average Daily Sales"
        maximum_label = "Highest Forecast"
        minimum_label = "Lowest Forecast"
        chart_title = "Daily Sales Forecast"
        table_title = "Daily Forecast Details"
        date_label = "Date"
        sales_label = "Predicted Sales"
        days_label = "Forecast Day"
        model_label = "Model"
        last_actual_label = "Last Actual Data Date"
        start_label = "Forecast Start"
        end_label = "Forecast End"
        days_suffix = "days"
        loading_message = "Generating forecast..."
        error_title = "Forecast generation failed"
        source_note = (
            "These are historical forecasts beginning after the latest "
            "date in the dataset, not forecasts starting today."
        )

    selected_horizon = st.selectbox(
        horizon_label,
        options=list(get_supported_horizons()),
        index=0,
        format_func=lambda value: f"{value} {days_suffix}",
        key="ri_forecast_horizon",
    )

    with st.spinner(loading_message):
        result = get_forecast(selected_horizon)

    if result["status"] == "success":
        forecast_data = result["data"].copy()

        if not forecast_data.empty:
            total_sales = float(
                forecast_data["predicted_sales"].sum()
            )
            average_sales = float(
                forecast_data["predicted_sales"].mean()
            )

            max_row = forecast_data.loc[
                forecast_data["predicted_sales"].idxmax()
            ]
            min_row = forecast_data.loc[
                forecast_data["predicted_sales"].idxmin()
            ]

            def number(value):
                return f"{value:,.0f}"

            col1, col2 = st.columns(2)

            with col1:
                st.metric(total_label, number(total_sales))

            with col2:
                st.metric(average_label, number(average_sales))

            col3, col4 = st.columns(2)

            with col3:
                st.metric(
                    maximum_label,
                    number(max_row["predicted_sales"]),
                    help=pd_date(max_row["date"]),
                )

            with col4:
                st.metric(
                    minimum_label,
                    number(min_row["predicted_sales"]),
                    help=pd_date(min_row["date"]),
                )

            st.divider()

            st.subheader(chart_title)

            chart_data = forecast_data[
                ["date", "predicted_sales"]
            ].copy()

            chart_data["date"] = pd.to_datetime(
                chart_data["date"]
            ).dt.strftime("%b %d")

            st.line_chart(
                chart_data,
                x="date",
                y="predicted_sales",
                height=380,
                width="stretch",
            )

            st.subheader(table_title)

            display_data = forecast_data.copy()
            display_data["date"] = display_data["date"].apply(
                pd_date
            )
            display_data["predicted_sales"] = (
                display_data["predicted_sales"].round(2)
            )

            display_data = display_data.rename(
                columns={
                    "date": date_label,
                    "predicted_sales": sales_label,
                    "days_ahead": days_label,
                }
            )

            st.dataframe(
                display_data,
                width="stretch",
                hide_index=True,
            )

            st.divider()
            st.subheader(
                "معلومات النموذج" if is_ar else "Model Information"
            )

            info1, info2, info3 = st.columns(3)

            with info1:
                st.metric(model_label, result["model_name"])

            with info2:
                st.metric(
                    last_actual_label,
                    pd_date(result["last_actual_date"]),
                )

            with info3:
                st.metric(
                    horizon_label,
                    f"{selected_horizon} {days_suffix}",
                )

            st.caption(
                f"{start_label}: {pd_date(result['forecast_start'])}"
                f" | {end_label}: {pd_date(result['forecast_end'])}"
            )

            st.info(source_note)

        else:
            st.warning(
                "لا توجد بيانات توقعات."
                if is_ar else "No forecast data is available."
            )
    else:
        st.error(
            f"{error_title}: "
            f"{result.get('message', 'Unknown error')}"
        )

    # ==========================================
    # 2. Family-level business forecast
    # ==========================================

    st.divider()

    if is_ar:
        st.header("توقعات الطلب حسب فئات المنتجات")
        st.markdown(
            "تعرف على الفئات المتوقع ارتفاع مبيعاتها أو تراجعها "
            "خلال الثلاثين يوماً التالية."
        )
        family_total_label = "إجمالي المبيعات المتوقعة للفئات"
        family_count_label = "عدد الفئات"
        growing_label = "فئات متوقع نموها"
        family_chart_title = "المبيعات المتوقعة حسب الفئة"
        family_table_title = "تقرير الفئات التجاري"
        family_name_label = "الفئة"
        previous_label = "مبيعات آخر 30 يوماً"
        predicted_label = "مبيعات 30 يوماً قادمة"
        growth_label = "التغير المتوقع"
        direction_label = "اتجاه الطلب"
        accuracy_label = "خطأ التوقع التاريخي"
        reliability_label = "موثوقية النموذج"
        increasing = "ارتفاع"
        decreasing = "انخفاض"
        stable = "مستقر"
        strong = "جيدة"
        moderate = "متوسطة"
        weak = "ضعيفة"
        not_evaluated = "غير مقيّمة"
        reliability_note = (
            "تنبيه: نسب النمو المرتفعة في بعض الفئات لا تعني بالضرورة "
            "زيادة مؤكدة في الطلب. راجع موثوقية النموذج؛ فالفئات ذات "
            "الخطأ المرتفع تحتاج إلى الحذر عند اتخاذ قرارات الشراء."
        )
        family_source_note = (
            "هذا التوقع يغطي 30 يوماً، ويجمع بيانات المتاجر "
            "المشمولة في مجموعة البيانات. لا يمثل توقعاً مستقلاً لكل متجر."
        )
    else:
        st.header("Demand Forecast by Product Family")
        st.markdown(
            "See which product families are expected to grow "
            "or decline over the next 30-day forecast period."
        )
        family_total_label = "Total Forecasted Family Sales"
        family_count_label = "Product Families"
        growing_label = "Families Expected to Grow"
        family_chart_title = "Forecasted Sales by Family"
        family_table_title = "Business Report by Family"
        family_name_label = "Product Family"
        previous_label = "Previous 30-Day Sales"
        predicted_label = "Next 30-Day Forecast"
        growth_label = "Expected Change"
        direction_label = "Demand Direction"
        accuracy_label = "Historical Forecast Error"
        reliability_label = "Model Reliability"
        increasing = "Increasing"
        decreasing = "Decreasing"
        stable = "Stable"
        strong = "Strong"
        moderate = "Moderate"
        weak = "Weak"
        not_evaluated = "Not Evaluated"
        reliability_note = (
            "Important: High growth percentages do not necessarily mean "
            "a reliable increase in demand. Check model reliability; "
            "families with high historical errors require caution."
        )
        family_source_note = (
            "This is a 30-day forecast aggregated across the stores "
            "in the dataset. It is not a separate forecast for each store."
        )

    family_result = get_family_forecast()

    if family_result["status"] != "success":
        st.error(
            "تعذر تحميل توقعات الفئات: " + family_result["message"]
            if is_ar
            else "Could not load family forecasts: "
            + family_result["message"]
        )
        return

    family_data = family_result["data"].copy()

    if family_data.empty:
        st.info(
            "لا توجد توقعات للفئات."
            if is_ar else "No family forecasts are available."
        )
        return

    # Business KPIs
    total_family_sales = family_result["total_predicted_sales"]

    growing_count = int(
        (family_data["demand_direction"] == "Increasing").sum()
    )

    kpi1, kpi2, kpi3 = st.columns(3)

    with kpi1:
        st.metric(
            family_total_label,
            f"{total_family_sales:,.0f}",
        )

    with kpi2:
        st.metric(
            family_count_label,
            family_result["family_count"],
        )

    with kpi3:
        st.metric(
            growing_label,
            growing_count,
        )

    # Family forecast chart
    st.subheader(family_chart_title)

    chart_family = family_data.sort_values(
        "predicted_sales",
        ascending=False,
    ).head(33)

    chart_family = chart_family.set_index(
        "family_ar" if is_ar else "family"
    )

    st.bar_chart(
        chart_family[["predicted_sales"]],
        height=520,
        width="stretch",
    )

    # Business report table
    st.subheader(family_table_title)

    display_family = family_data.copy()

    display_family[family_name_label] = (
        display_family["family_ar"]
        if is_ar
        else display_family["family"]
    )

    display_family[direction_label] = (
        display_family["demand_direction"].map({
            "Increasing": increasing,
            "Decreasing": decreasing,
            "Stable": stable,
        }).fillna(display_family["demand_direction"])
    )

    display_family[reliability_label] = (
        display_family["model_performance"].map({
            "Strong": strong,
            "Moderate": moderate,
            "Weak": weak,
            "Not Evaluated": not_evaluated,
        }).fillna(display_family["model_performance"])
    )

    # Sort before renaming columns
    display_family = display_family.sort_values(
        "predicted_sales",
        ascending=False,
    )

    display_family = display_family.rename(
        columns={
            "previous_30d_sales": previous_label,
            "predicted_sales": predicted_label,
            "growth_pct": growth_label,
            "validation_wape_pct": accuracy_label,
        }
    )

    display_columns = [
        family_name_label,
        previous_label,
        predicted_label,
        growth_label,
        direction_label,
        accuracy_label,
        reliability_label,
    ]

    display_family = display_family[display_columns].copy()

    st.dataframe(
        display_family.style.format({
            previous_label: "{:,.2f}",
            predicted_label: "{:,.2f}",
            growth_label: "{:+.2f}%",
            accuracy_label: "{:.2f}%",
        }, na_rep="—"),
        width="stretch",
        hide_index=True,
    )

    st.warning(reliability_note)
    st.caption(family_source_note)


def pd_date(value):
    """Format a date consistently for display."""
    return pd.to_datetime(value).strftime("%Y-%m-%d")
