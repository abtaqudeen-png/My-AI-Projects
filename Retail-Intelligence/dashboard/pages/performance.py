
import pandas as pd
import streamlit as st

from services.metrics_service import get_model_comparison
from utils.translations import get_language


def render_performance():
    """Render historical model performance comparison."""

    is_ar = get_language() == "ar"

    result = get_model_comparison()

    if result["status"] != "success":
        st.error(
            "تعذر تحميل نتائج التقييم."
            if is_ar else "Unable to load evaluation results."
        )
        return

    models = result["models"]
    improvements = result["improvements"]

    baseline = models["Baseline"]
    lightgbm = models["LightGBM"]

    if is_ar:
        st.title("تحليل أداء النماذج")
        st.markdown(
            "مقارنة أداء نموذج Baseline مع نموذج LightGBM "
            "باستخدام نتائج التقييم التاريخية."
        )
        improvement_title = "نسبة انخفاض الخطأ"
        mae_label = "تحسن MAE"
        rmse_label = "تحسن RMSE"
        wape_label = "تحسن WAPE"
        comparison_title = "مقارنة مقاييس النماذج"
        chart_title = "مقارنة الأخطاء"
        mae_description = "متوسط الخطأ المطلق"
        rmse_description = "الجذر التربيعي لمتوسط مربع الخطأ"
        wape_description = "متوسط الخطأ المطلق الموزون"
        accuracy_title = "دقة التقييم التاريخية"
        baseline_label = "Baseline"
        lightgbm_label = "LightGBM"
        period_title = "فترة التقييم"
        note = (
            "هذه النتائج تخص فترة اختبار تاريخية مدتها 30 يوماً "
            "من 17 يوليو إلى 15 أغسطس 2017، ولا تمثل ضماناً "
            "لدقة التوقعات المستقبلية."
        )
    else:
        st.title("Model Performance")
        st.markdown(
            "Historical performance comparison between "
            "the Baseline and LightGBM models."
        )
        improvement_title = "Error Reduction"
        mae_label = "MAE Improvement"
        rmse_label = "RMSE Improvement"
        wape_label = "WAPE Improvement"
        comparison_title = "Model Metrics Comparison"
        chart_title = "Error Metrics Comparison"
        mae_description = "Mean Absolute Error"
        rmse_description = "Root Mean Squared Error"
        wape_description = "Weighted Absolute Percentage Error"
        accuracy_title = "Historical Evaluation Accuracy"
        baseline_label = "Baseline"
        lightgbm_label = "LightGBM"
        period_title = "Evaluation Period"
        note = (
            "These results belong to a historical 30-day test period "
            "from July 17 to August 15, 2017. They do not guarantee "
            "future forecast accuracy."
        )

    # ------------------------------------------
    # Improvement KPIs
    # ------------------------------------------

    st.subheader(improvement_title)

    col1, col2, col3 = st.columns(3)

    for col, label, metric in [
        (col1, mae_label, "MAE"),
        (col2, rmse_label, "RMSE"),
        (col3, wape_label, "WAPE"),
    ]:
        with col:
            st.metric(
                label=label,
                value=f"{improvements[metric]:.2f}%",
            )

    st.divider()

    # ------------------------------------------
    # Model comparison table
    # ------------------------------------------

    st.subheader(comparison_title)

    comparison_data = pd.DataFrame(
        {
            baseline_label: baseline,
            lightgbm_label: lightgbm,
        }
    )

    st.dataframe(
        comparison_data.style.format({
            "MAE": "{:,.2f}",
            "RMSE": "{:,.2f}",
            "WAPE": "{:.2f}%",
            "Accuracy": "{:.2f}%",
        }),
        use_container_width=True,
    )

    st.divider()

    # ------------------------------------------
    # Individual error charts
    # ------------------------------------------

    st.subheader(chart_title)

    chart_labels = {
        "MAE": mae_description,
        "RMSE": rmse_description,
        "WAPE": wape_description,
    }

    for metric, description in chart_labels.items():
        st.markdown(f"**{metric} — {description}**")

        chart_data = pd.DataFrame(
            {
                baseline_label: [baseline[metric]],
                lightgbm_label: [lightgbm[metric]],
            },
            index=[metric],
        )

        st.bar_chart(
            chart_data,
            use_container_width=True,
        )

    st.divider()

    # ------------------------------------------
    # Accuracy comparison
    # ------------------------------------------

    st.subheader(accuracy_title)

    acc1, acc2 = st.columns(2)

    with acc1:
        st.metric(
            baseline_label,
            f"{baseline['Accuracy']:.2f}%",
        )

    with acc2:
        st.metric(
            lightgbm_label,
            f"{lightgbm['Accuracy']:.2f}%",
            delta=f"{lightgbm['Accuracy'] - baseline['Accuracy']:.2f}%",
        )

    # ------------------------------------------
    # Evaluation metadata
    # ------------------------------------------

    st.divider()

    st.subheader(period_title)

    period = result["evaluation_period"]

    p1, p2, p3 = st.columns(3)

    with p1:
        st.metric(
            "Start" if not is_ar else "البداية",
            period["start"],
        )

    with p2:
        st.metric(
            "End" if not is_ar else "النهاية",
            period["end"],
        )

    with p3:
        st.metric(
            "Days" if not is_ar else "المدة",
            result["evaluation_days"],
        )

    st.info(note)
