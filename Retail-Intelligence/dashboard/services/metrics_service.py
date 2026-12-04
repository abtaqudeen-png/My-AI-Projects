
from typing import Any


SUPPORTED_METRICS = ("MAE", "RMSE", "WAPE")

# Historical evaluation results from the training notebook.
# Test period: 2017-07-17 to 2017-08-15.

EVALUATION_RESULTS = {
    "Baseline": {
        "MAE": 110424.76,
        "RMSE": 126494.27,
        "WAPE": 13.26,
        "Accuracy": 86.74,
    },
    "LightGBM": {
        "MAE": 48632.86,
        "RMSE": 79349.00,
        "WAPE": 5.84,
        "Accuracy": 94.16,
    },
}


def get_model_metrics(model_name: str = "LightGBM") -> dict[str, Any]:
    """Return verified historical evaluation metrics."""

    if model_name not in EVALUATION_RESULTS:
        return {
            "status": "unsupported_model",
            "model": model_name,
            "metrics": None,
            "message": "Unsupported model.",
        }

    return {
        "status": "success",
        "model": model_name,
        "metrics": EVALUATION_RESULTS[model_name].copy(),
        "evaluation_period": {
            "start": "2017-07-17",
            "end": "2017-08-15",
        },
        "evaluation_days": 30,
        "source": "02_baseline_model_EN.ipynb",
    }


def get_model_comparison() -> dict[str, Any]:
    """Return the historical comparison between Baseline and LightGBM."""

    baseline = EVALUATION_RESULTS["Baseline"]
    lightgbm = EVALUATION_RESULTS["LightGBM"]

    improvements = {}

    for metric in SUPPORTED_METRICS:
        if baseline[metric] != 0:
            improvements[metric] = round(
                (1 - lightgbm[metric] / baseline[metric]) * 100,
                2,
            )

    return {
        "status": "success",
        "models": {
            "Baseline": baseline.copy(),
            "LightGBM": lightgbm.copy(),
        },
        "improvements": improvements,
        "evaluation_period": {
            "start": "2017-07-17",
            "end": "2017-08-15",
        },
        "evaluation_days": 30,
    }


def get_supported_metrics() -> tuple[str, ...]:
    """Return the supported evaluation metrics."""
    return SUPPORTED_METRICS
