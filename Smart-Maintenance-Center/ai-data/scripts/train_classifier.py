"""Train Baseline v1 maintenance-category classifier.

Data: ai-data/processed/synthetic_arabic_reports.jsonl only
(800 synthetic Arabic reports, 100 per approved category).
Method: TF-IDF (word 1-2 grams) + Logistic Regression.
Evaluation: stratified 80/20 holdout, seed 42. The saved model is
then refit on all 800 reports; reported metrics are the holdout ones.
This is an experimental baseline, NOT production-approved, and its
accuracy on synthetic data says nothing about real customer reports.
"""

import json
from collections import Counter
from pathlib import Path

import joblib
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "ai-data" / "processed" / "synthetic_arabic_reports.jsonl"
MODEL_DIR = ROOT / "ai-data" / "models"
MODEL_PATH = MODEL_DIR / "maintenance_classifier_v1.joblib"
METRICS_PATH = MODEL_DIR / "maintenance_classifier_v1_metrics.json"
SEED = 42

CATEGORIES = [
    "Plumbing", "Electrical", "HVAC", "Carpentry",
    "Painting", "Elevators", "Civil & Structural", "Other",
]


def build_pipeline() -> Pipeline:
    return Pipeline([
        ("tfidf", TfidfVectorizer(
            ngram_range=(1, 2), sublinear_tf=True, min_df=1,
        )),
        ("clf", LogisticRegression(max_iter=1000, alpha=0.1, random_state=SEED)),
    ])


def main() -> None:
    rows = [json.loads(line) for line in DATA.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(rows) == 800, len(rows)
    counts = Counter(r["category"] for r in rows)
    assert counts == Counter({c: 100 for c in CATEGORIES}), counts
    assert all(r["source"] == "synthetic" and r["language"] == "ar" for r in rows)
    texts = [r["text"] for r in rows]
    labels = [r["category"] for r in rows]

    x_train, x_test, y_train, y_test = train_test_split(
        texts, labels, test_size=0.2, random_state=SEED, stratify=labels,
    )
    holdout = build_pipeline().fit(x_train, y_train)
    pred = holdout.predict(x_test)
    report = classification_report(
        y_test, pred, labels=CATEGORIES, output_dict=True, zero_division=0,
    )
    metrics = {
        "model": "maintenance_classifier_v1",
        "status": "Baseline Model - Version 1 (experimental, not production-approved)",
        "algorithm": "Logistic Regression",
        "features": "TF-IDF word 1-2 grams, sublinear_tf",
        "language": "ar",
        "categories": CATEGORIES,
        "data_source": "synthetic_arabic_reports.jsonl (synthetic only)",
        "records": len(rows),
        "split": "stratified 80/20 holdout, seed 42 (640 train / 160 test)",
        "holdout_accuracy": accuracy_score(y_test, pred),
        "per_category": {
            c: {k: report[c][k] for k in ("precision", "recall", "f1-score", "support")}
            for c in CATEGORIES
        },
        "macro_avg_f1": report["macro avg"]["f1-score"],
        "saved_model": "refit on all 800 synthetic reports after holdout evaluation",
        "sklearn_version": sklearn.__version__,
        "joblib_version": joblib.__version__,
    }

    final = build_pipeline().fit(texts, labels)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(final, MODEL_PATH)
    METRICS_PATH.write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8",
    )
    print(json.dumps(metrics, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
