
from typing import Any

import pandas as pd
import streamlit as st

try:
    from utils.paths import REPORTS_DIR
except ModuleNotFoundError as exc:
    if exc.name != "utils":
        raise
    from dashboard.utils.paths import REPORTS_DIR


FAMILY_REPORT_PATH = REPORTS_DIR / "Family_Business_Report.csv"

REQUIRED_COLUMNS = [
    "family",
    "family_ar",
    "previous_30d_sales",
    "predicted_sales",
    "sales_change",
    "growth_pct",
    "demand_direction",
    "validation_wape_pct",
    "model_performance",
]


@st.cache_data(show_spinner=False)
def _load_family_report() -> pd.DataFrame:
    """Load and validate the saved family business report."""

    if not FAMILY_REPORT_PATH.exists():
        raise FileNotFoundError(
            f"Family business report not found: {FAMILY_REPORT_PATH}"
        )

    report = pd.read_csv(
        FAMILY_REPORT_PATH,
        encoding="utf-8-sig",
    )

    missing_columns = [
        column
        for column in REQUIRED_COLUMNS
        if column not in report.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Family report is missing columns: {missing_columns}"
        )

    if report.empty:
        raise ValueError("The family business report is empty.")

    report = report[REQUIRED_COLUMNS].copy()

    numeric_columns = [
        "previous_30d_sales",
        "predicted_sales",
        "sales_change",
        "growth_pct",
        "validation_wape_pct",
    ]

    for column in numeric_columns:
        report[column] = pd.to_numeric(
            report[column],
            errors="coerce",
        )

    report["family"] = report["family"].astype(str)
    report["family_ar"] = report["family_ar"].fillna("")
    report["demand_direction"] = (
        report["demand_direction"].fillna("Unknown")
    )
    report["model_performance"] = (
        report["model_performance"].fillna("Not Evaluated")
    )

    return report


def get_family_forecast() -> dict[str, Any]:
    """Return validated family-level forecasts for dashboard use."""

    try:
        report = _load_family_report()

        return {
            "status": "success",
            "message": "Family forecast report loaded successfully.",
            "data": report.copy(),
            "family_count": len(report),
            "total_predicted_sales": float(
                report["predicted_sales"].sum()
            ),
            "source": str(FAMILY_REPORT_PATH),
        }

    except Exception as exc:
        return {
            "status": "error",
            "message": str(exc),
            "data": None,
            "family_count": 0,
            "total_predicted_sales": None,
            "source": str(FAMILY_REPORT_PATH),
        }


def clear_family_forecast_cache() -> None:
    """Clear cached family report data after report updates."""

    _load_family_report.clear()
