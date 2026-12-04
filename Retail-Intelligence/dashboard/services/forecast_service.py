
from typing import Any

import joblib
import numpy as np
import pandas as pd

try:
    from utils.paths import DATA_DIR, MODELS_DIR
except ModuleNotFoundError as exc:
    if exc.name != "utils":
        raise
    from dashboard.utils.paths import DATA_DIR, MODELS_DIR


SUPPORTED_HORIZONS = (7, 14, 30)

DATA_PATH = DATA_DIR / "train.csv"
MODEL_PATH = MODELS_DIR / "lightgbm" / "lightgbm_model.joblib"


def _load_daily_sales() -> pd.Series:
    """Load actual sales and aggregate them into a continuous daily series."""

    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Sales data not found: {DATA_PATH}")

    data = pd.read_csv(DATA_PATH, usecols=["date", "sales"])

    data["date"] = pd.to_datetime(data["date"], errors="coerce")
    data["sales"] = pd.to_numeric(data["sales"], errors="coerce")

    if data["date"].isna().any():
        raise ValueError("The sales data contains invalid dates.")

    if data["sales"].isna().any():
        raise ValueError("The sales data contains invalid sales values.")

    daily_sales = (
        data.groupby("date")["sales"]
        .sum()
        .sort_index()
    )

    if daily_sales.empty:
        raise ValueError("No sales records are available.")

    complete_dates = pd.date_range(
        start=daily_sales.index.min(),
        end=daily_sales.index.max(),
        freq="D",
    )

    daily_sales = daily_sales.reindex(
        complete_dates,
        fill_value=0,
    )

    daily_sales.index.name = "date"

    return daily_sales.astype(float)


def _load_model_bundle() -> dict[str, Any]:
    """Load and validate the saved LightGBM model bundle."""

    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Model file not found: {MODEL_PATH}")

    bundle = joblib.load(MODEL_PATH)

    if not isinstance(bundle, dict):
        raise ValueError("The saved model bundle has an invalid format.")

    required_keys = {
        "model",
        "feature_columns",
        "forecast_horizon",
    }

    missing_keys = required_keys - set(bundle)

    if missing_keys:
        raise ValueError(
            f"Model bundle is missing keys: {sorted(missing_keys)}"
        )

    if not callable(getattr(bundle["model"], "predict", None)):
        raise ValueError("The saved model does not provide predict().")

    if not isinstance(bundle["feature_columns"], (list, tuple)):
        raise ValueError("Model feature_columns must be a list or tuple.")

    return bundle


def _build_forecast_features(
    daily_sales: pd.Series,
    horizon: int,
    feature_columns: list[str],
) -> pd.DataFrame:
    """
    Build future features following the notebook training methodology.

    Historical sales features are calculated once from the latest
    actual data and remain constant throughout the forecast horizon.
    """

    if len(daily_sales) < 30:
        raise ValueError(
            "At least 30 days of historical sales are required."
        )

    last_date = daily_sales.index.max()

    future_dates = pd.date_range(
        start=last_date + pd.Timedelta(days=1),
        periods=horizon,
        freq="D",
    )

    # Calculate historical features once at the forecast origin.
    history = daily_sales.loc[:last_date]

    historical_features = {
        "sales_last_day": float(history.iloc[-1]),
        "sales_last_7_days_mean": float(history.tail(7).mean()),
        "sales_last_30_days_mean": float(history.tail(30).mean()),
        "sales_last_7_days_sum": float(history.tail(7).sum()),
    }

    # Calendar features change for every future date.
    # Historical features remain fixed, matching notebook training.
    features = pd.DataFrame({
        "day_of_week": future_dates.dayofweek,
        "day_of_month": future_dates.day,
        "month": future_dates.month,
        "year": future_dates.year,
        "is_weekend": (future_dates.dayofweek >= 5).astype(int),
        "days_ahead": np.arange(1, horizon + 1),
    })

    for feature, value in historical_features.items():
        features[feature] = value

    missing_features = set(feature_columns) - set(features.columns)

    if missing_features:
        raise ValueError(
            f"Unsupported model features: {sorted(missing_features)}"
        )

    features = features.loc[:, list(feature_columns)]

    if not np.isfinite(features.to_numpy(dtype=float)).all():
        raise ValueError("Forecast features contain invalid numeric values.")

    return features


def get_forecast(horizon: int = 7) -> dict[str, Any]:
    """
    Generate operational sales forecasts using the saved LightGBM model.

    Forecasts start after the latest actual date in train.csv.
    No model retraining or synthetic historical sales are used.
    """

    if horizon not in SUPPORTED_HORIZONS:
        return {
            "status": "invalid_horizon",
            "message": "Supported horizons are 7, 14, and 30 days.",
            "horizon": horizon,
            "data": None,
        }

    try:
        daily_sales = _load_daily_sales()
        bundle = _load_model_bundle()

        model = bundle["model"]
        feature_columns = list(bundle["feature_columns"])
        model_horizon = int(bundle["forecast_horizon"])

        if horizon > model_horizon:
            raise ValueError(
                f"The model supports up to {model_horizon} forecast days."
            )

        features = _build_forecast_features(
            daily_sales=daily_sales,
            horizon=horizon,
            feature_columns=feature_columns,
        )

        predictions = np.asarray(
            model.predict(features),
            dtype=float,
        ).reshape(-1)

        if len(predictions) != horizon:
            raise ValueError(
                "The model returned an unexpected number of predictions."
            )

        if not np.isfinite(predictions).all():
            raise ValueError("The model returned invalid predictions.")

        # Daily sales cannot be negative.
        predictions = np.maximum(predictions, 0)

        last_actual_date = daily_sales.index.max()

        forecast_data = pd.DataFrame({
            "date": pd.date_range(
                start=last_actual_date + pd.Timedelta(days=1),
                periods=horizon,
                freq="D",
            ),
            "predicted_sales": predictions,
            "days_ahead": np.arange(1, horizon + 1),
        })

        return {
            "status": "success",
            "message": "Forecast generated successfully.",
            "horizon": horizon,
            "data": forecast_data,
            "model_name": bundle.get("model_name", "LightGBM"),
            "source": str(DATA_PATH),
            "model_path": str(MODEL_PATH),
            "last_actual_date": last_actual_date,
            "forecast_start": forecast_data["date"].min(),
            "forecast_end": forecast_data["date"].max(),
            "historical_days": len(daily_sales),
            "historical_features": {
                "sales_last_day": float(daily_sales.iloc[-1]),
                "sales_last_7_days_mean": float(daily_sales.tail(7).mean()),
                "sales_last_30_days_mean": float(daily_sales.tail(30).mean()),
                "sales_last_7_days_sum": float(daily_sales.tail(7).sum()),
            },
        }

    except Exception as exc:
        return {
            "status": "error",
            "message": str(exc),
            "horizon": horizon,
            "data": None,
        }


def get_supported_horizons() -> tuple[int, ...]:
    """Return the forecast horizons supported by the dashboard."""
    return SUPPORTED_HORIZONS
