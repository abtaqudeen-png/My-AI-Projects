"""Baseline v1 ML ticket-category classifier (experimental).

Logistic Regression + TF-IDF over synthetic Arabic reports only.
Runtime inference is pure Python over parameters exported from the
trained model (ai-data/models/maintenance_classifier_v1_params.json.gz,
see ai-data/scripts/export_lightweight.py): scikit-learn/scipy/numpy
pushed the Vercel function bundle over its 225MB limit, while the
model itself is only a vocabulary, idf weights and coefficients.
The .joblib remains the canonical trained artifact.

Loaded once per process, lazily on first use. It only *suggests* a
category with a confidence score for display in the customer summary:
system rules remain the authority for maintenance type, severity,
priority and safety, and a model failure never blocks ticket
submission. Replace the params file (or ML_PARAMS_PATH) to ship a
newer version.
"""

import gzip
import json
import logging
import math
import os
import re
from collections import Counter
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

_params = None
_load_failed = False


def _params_path() -> Path:
    override = os.environ.get("ML_PARAMS_PATH")
    if override:
        return Path(override)
    # backend/app/ai/classifier.py -> Smart-Maintenance-Center/ai-data/...
    return (
        Path(__file__).resolve().parents[3]
        / "ai-data" / "models" / "maintenance_classifier_v1_params.json.gz"
    )


def _load_params():
    """Load once; remember failure so requests stay fast and safe."""
    global _params, _load_failed
    if _params is not None or _load_failed:
        return _params
    try:
        with gzip.open(_params_path(), "rt", encoding="utf-8") as fh:
            _params = json.load(fh)
    except Exception:  # missing/corrupt params: degrade, never crash
        logger.exception("ML classifier unavailable; continuing without it")
        _load_failed = True
        _params = None
    return _params


def warm_up() -> bool:
    """Called once at application startup; returns availability."""
    return _load_params() is not None


def predict_proba(text: str) -> list[float] | None:
    """Reproduce the trained pipeline's predict_proba exactly:
    lowercase, (?u)\\b\\w\\w+\\b tokens, word 1-2 grams, sublinear tf,
    idf weighting, l2 norm, then softmax(coef . x + intercept)."""
    params = _load_params()
    if params is None:
        return None
    tokens = re.findall(r"(?u)\b\w\w+\b", text.lower())
    ngrams = tokens + [f"{a} {b}" for a, b in zip(tokens, tokens[1:])]
    vocabulary = params["vocabulary"]
    idf = params["idf"]
    counts = Counter(
        vocabulary[gram] for gram in ngrams if gram in vocabulary
    )
    features = {
        idx: (1.0 + math.log(count)) * idf[idx]
        for idx, count in counts.items()
    }
    norm = math.sqrt(sum(value * value for value in features.values()))
    if norm > 0:
        features = {idx: value / norm for idx, value in features.items()}
    scores = []
    for coef, intercept in zip(params["coef"], params["intercept"]):
        scores.append(
            intercept + sum(coef[idx] * value for idx, value in features.items())
        )
    peak = max(scores)
    exps = [math.exp(score - peak) for score in scores]
    total = sum(exps)
    return [value / total for value in exps]


def classify(text: str) -> dict | None:
    """Return {category, category_ar, confidence, low_confidence,
    model_version} or None when unavailable/failed. Never raises."""
    if not text or not text.strip():
        return None
    params = _load_params()
    if params is None:
        return None
    try:
        probabilities = predict_proba(text)
        best = max(range(len(probabilities)), key=probabilities.__getitem__)
        category = str(params["classes"][best])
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
