import streamlit as st

from utils.translations import t, get_language
from components.header import render_header


def render_about():
    """About page describing the project as documented in its README."""
    ar = get_language() == "ar"
    render_header(title_key="about.title", description_key="about.description",
                  eyebrow_key="about.eyebrow")

    if ar:
        st.subheader(t("about.project_objective"))
        st.write(
            "تطبيق تحليلي يعتمد على البيانات، صُمم لمساعدة تجار التجزئة على فهم أداء "
            "المبيعات، وتحليل الاتجاهات التاريخية، والتنبؤ بالطلب المستقبلي باستخدام "
            "تقنيات تعلم الآلة. يجمع المشروع بين تحليل البيانات والنمذجة التنبؤية "
            "ولوحات المعلومات التفاعلية ومساعد ذكي يعتمد على توليد الإجابات المعزز "
            "بالاسترجاع (RAG)، ضمن تطبيق يدعم اللغتين العربية والإنجليزية."
        )
        st.subheader(t("about.methodology"))
        st.write(
            "يعتمد المشروع على بيانات المبيعات التاريخية لبناء خصائص تساعد نماذج تعلم "
            "الآلة على فهم أنماط الطلب: الخصائص الزمنية مثل يوم الأسبوع والشهر والسنة، "
            "وقيم المبيعات السابقة، والمتوسطات المتحركة، ومعلومات فئات المنتجات. "
            "ويستخدم نموذج التنبؤ على مستوى فئات المنتجات خوارزمية LightGBM."
        )
        st.subheader(t("about.forecast_scope"))
        st.write(
            "التنبؤ بالمبيعات اليومية المستقبلية، والتنبؤ بطلب 33 فئة من المنتجات "
            "خلال أفق تنبؤ يبلغ 30 يوماً."
        )
        st.subheader(t("about.models"))
        st.write("LightGBM للتعلم من بيانات المبيعات التاريخية والخصائص الزمنية المُهندسة.")
        st.subheader(t("about.metrics"))
        st.write(
            "يُقيَّم أداء النماذج باستخدام بيانات تاريخية مخصصة للاختبار، وبمقاييس "
            "MAE وRMSE وWAPE، وتعتمد عملية تقييم نموذج فئات المنتجات على آخر 30 يوماً "
            "من البيانات التاريخية."
        )
        st.subheader(t("about.data_granularity"))
        st.write(t("about.daily_granularity"))
        st.subheader("المساعد الذكي وRAG")
        st.write(
            "يجمع المساعد الذكي بين قدرات نماذج اللغة الكبيرة ونظام استرجاع المعرفة "
            "من مستندات PDF باللغتين العربية والإنجليزية، باستخدام PyMuPDF لمعالجة "
            "المستندات، وSentence Transformers للتمثيلات المتجهية متعددة اللغات، "
            "وChromaDB للتخزين والاسترجاع الدلالي، وGroq API لتوليد الإجابات، مع "
            "توثيق المصادر بأسماء المستندات وأرقام الصفحات."
        )
        st.subheader("التقنيات المستخدمة")
        st.write(
            "Python وPandas وLightGBM وStreamlit وPlotly وJupyter Notebook وGroq API "
            "وSentence Transformers وChromaDB وPyMuPDF."
        )
    else:
        st.subheader(t("about.project_objective"))
        st.write(
            "A data-driven analytics application designed to help retailers understand "
            "sales performance, analyse historical trends, and forecast future demand "
            "using machine learning. It combines data analysis, predictive modelling, "
            "interactive dashboards, and an AI assistant based on retrieval-augmented "
            "generation (RAG), in an application supporting Arabic and English."
        )
        st.subheader(t("about.methodology"))
        st.write(
            "The project builds features from historical sales data that help machine "
            "learning models understand demand patterns: temporal features such as day "
            "of week, month and year, lag values, rolling averages, and product-family "
            "information. The product-family forecasting model uses LightGBM."
        )
        st.subheader(t("about.forecast_scope"))
        st.write(
            "Forecasting future daily sales, and forecasting demand for 33 product "
            "families over a 30-day horizon."
        )
        st.subheader(t("about.models"))
        st.write("LightGBM, learning from historical sales data and engineered temporal features.")
        st.subheader(t("about.metrics"))
        st.write(
            "Models are evaluated on held-out historical data using MAE, RMSE and WAPE; "
            "the product-family model is evaluated on the last 30 days of historical data."
        )
        st.subheader(t("about.data_granularity"))
        st.write(t("about.daily_granularity"))
        st.subheader("AI Assistant & RAG")
        st.write(
            "The assistant combines large language model capabilities with knowledge "
            "retrieval from Arabic and English PDF documents, using PyMuPDF for document "
            "processing, Sentence Transformers for multilingual embeddings, ChromaDB for "
            "vector storage and semantic retrieval, and the Groq API for answer "
            "generation, with sources documented by document name and page number."
        )
        st.subheader("Technologies Used")
        st.write(
            "Python, Pandas, LightGBM, Streamlit, Plotly, Jupyter Notebook, Groq API, "
            "Sentence Transformers, ChromaDB and PyMuPDF."
        )
