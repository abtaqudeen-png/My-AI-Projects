"""Baseline v1 ML ticket-category classifier (experimental).

Logistic Regression + TF-IDF over synthetic Arabic reports only
(ai-data/models/maintenance_classifier_v1.joblib). Loaded once per
process, lazily on first use. It only *suggests* a category with a
confidence score for display in the customer summary: system rules
remain the authority for maintenance type, severity, priority and
safety, and a model failure never blocks ticket submission.
Replace the .joblib file (or ML_MODEL_PATH) to ship a newer version.
"""

import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)

MODEL_VERSION = "maintenance_classifier_v1"
CATEGORY_AR = {
    "Plumbing": "السباكة",
    "Electrical": "الكهرباء",
    "HVAC": "التكييف",
    "Carpentry": "النجارة",
    "Painting": "الدهانات",
    "Elevators": "المصاعد",
    "Civil & Structural": "الأعمال المدنية والإنشائية",
    "Other": "أخرى",
}
# Below this, the UI must present the suggestion as low-confidence.
LOW_CONFIDENCE_THRESHOLD = 0.50

_model = None
_load_failed = False


def _model_path() -> Path:
    override = os.environ.get("ML_MODEL_PATH")
    if override:
        return Path(override)
    # backend/app/ai/classifier.py -> Smart-Maintenance-Center/ai-data/...
    return (
        Path(__file__).resolve().parents[3]
        / "ai-data" / "models" / "maintenance_classifier_v1.joblib"
    )


def _load_model():
    """Load once; remember failure so requests stay fast and safe."""
    global _model, _load_failed
    if _model is not None or _load_failed:
        return _model
    try:
        import joblib

        _model = joblib.load(_model_path())
    except Exception:  # missing file/deps/corrupt model: degrade, never crash
        logger.exception("ML classifier unavailable; continuing without it")
        _load_failed = True
        _model = None
    return _model


def warm_up() -> bool:
    """Called once at application startup; returns availability."""
    return _load_model() is not None


def classify(text: str) -> dict | None:
    """Return {category, category_ar, confidence, low_confidence,
    model_version} or None when unavailable/failed. Never raises."""
    if not text or not text.strip():
        return None
    model = _load_model()
    if model is None:
        return None
    try:
        probabilities = model.predict_proba([text])[0]
        best = int(probabilities.argmax())
        category = str(model.classes_[best])
        confidence = float(probabilities[best])
    except Exception:
        logger.exception("ML classification failed; continuing without it")
        return None
    if category not in CATEGORY_AR:
        return None
    return {
        "category": category,
        "category_ar": CATEGORY_AR[category],
        "confidence": round(confidence, 4),
        "low_confidence": confidence < LOW_CONFIDENCE_THRESHOLD,
        "model_version": MODEL_VERSION,
    }
