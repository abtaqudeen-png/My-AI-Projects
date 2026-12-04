
from typing import Any

import numpy as np
import pandas as pd

try:
    from utils.paths import DATA_DIR
except ModuleNotFoundError as exc:
    if exc.name != "utils":
        raise
    from dashboard.utils.paths import DATA_DIR


def get_sales_data() -> dict[str, Any]:
    """
    Load and validate actual daily sales from the configured data directory.

    No sample data or fabricated sales values are generated.
    """

    if not DATA_DIR.exists():
        return {
            "status": "not_configured",
            "message": "Data directory does not exist.",
            "data": None,
            "source": None,
        }

    # Prefer the verified project training dataset.
    train_file = DATA_DIR / "train.csv"

    if train_file.exists():
        source_path = train_file
    else:
        candidates = (
            sorted(DATA_DIR.glob("*.parquet"))
            + sorted(DATA_DIR.glob("*.csv"))
        )

        if not candidates:
            return {
                "status": "not_configured",
                "message": "No supported sales data file was found.",
                "data": None,
                "source": None,
            }

        source_path = candidates[0]

    try:
        if source_path.suffix.lower() == ".parquet":
            raw_data = pd.read_parquet(
                source_path,
                columns=["date", "sales"],
            )
        else:
            raw_data = pd.read_csv(
                source_path,
                usecols=["date", "sales"],
            )

        required_columns = {"date", "sales"}

        if not required_columns.issubset(raw_data.columns):
            raise ValueError("Required columns 'date' and 'sales' are missing.")

        raw_rows = len(raw_data)

        raw_data["date"] = pd.to_datetime(
            raw_data["date"],
            errors="coerce",
        )

        raw_data["sales"] = pd.to_numeric(
            raw_data["sales"],
            errors="coerce",
        )

        valid_mask = (
            raw_data["date"].notna()
            & raw_data["sales"].notna()
            & np.isfinite(raw_data["sales"])
        )

        clean_data = raw_data.loc[
            valid_mask,
            ["date", "sales"],
        ].copy()

        invalid_rows = raw_rows - len(clean_data)

        if clean_data.empty:
            raise ValueError("No valid sales records were found.")

        # Aggregate store and product sales into daily totals.
        daily_sales = (
            clean_data
            .groupby("date", as_index=False)["sales"]
            .sum()
            .sort_values("date")
        )

        # Preserve the same missing-day handling used by the forecast service.
        full_dates = pd.date_range(
            start=daily_sales["date"].min(),
            end=daily_sales["date"].max(),
            freq="D",
        )

        daily_sales = (
            daily_sales
            .set_index("date")
            .reindex(full_dates, fill_value=0)
            .rename_axis("date")
            .reset_index()
        )

        daily_sales["sales"] = daily_sales["sales"].astype(float)

        return {
            "status": "success",
            "message": "Sales data loaded and validated successfully.",
            "data": daily_sales,
            "source": str(source_path),
            "raw_rows": raw_rows,
            "valid_rows": len(clean_data),
            "invalid_rows": invalid_rows,
            "historical_days": len(daily_sales),
            "first_date": daily_sales["date"].min(),
            "last_date": daily_sales["date"].max(),
            "total_sales": float(daily_sales["sales"].sum()),
            "average_daily_sales": float(daily_sales["sales"].mean()),
        }

    except Exception as exc:
        return {
            "status": "error",
            "message": f"Could not load sales data: {exc}",
            "data": None,
            "source": str(source_path),
        }
