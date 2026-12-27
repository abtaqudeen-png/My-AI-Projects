"""Export trained TF-IDF + Logistic Regression parameters to a small
gzip JSON for dependency-free runtime inference.

Why: scikit-learn/scipy/numpy pushed the Vercel function bundle to
290.64MB, over the 225MB limit. The trained model itself is just a
vocabulary, idf weights and 8xN coefficients, so the backend can
reproduce predict_proba exactly in pure Python. The .joblib remains
the canonical trained artifact; rerun this after retraining.
"""

import gzip
import json
from pathlib import Path

import joblib

ROOT = Path(__file__).resolve().parents[2]
MODEL_PATH = ROOT / "ai-data" / "models" / "maintenance_classifier_v1.joblib"
PARAMS_PATH = ROOT / "ai-data" / "models" / "maintenance_classifier_v1_params.json.gz"


def main() -> None:
    model = joblib.load(MODEL_PATH)
    tfidf = model.named_steps["tfidf"]
    clf = model.named_steps["clf"]
    params = {
        "model_version": "maintenance_classifier_v1",
        "classes": [str(c) for c in clf.classes_],
        "vocabulary": {term: int(i) for term, i in tfidf.vocabulary_.items()},
        "idf": [round(float(x), 6) for x in tfidf.idf_],
        "coef": [[round(float(x), 6) for x in row] for row in clf.coef_],
        "intercept": [round(float(x), 6) for x in clf.intercept_],
        "token_pattern": r"(?u)\b\w\w+\b",
        "ngram_range": [1, 2],
        "sublinear_tf": True,
        "norm": "l2",
    }
    with gzip.open(PARAMS_PATH, "wt", encoding="utf-8") as fh:
        json.dump(params, fh, ensure_ascii=False, separators=(",", ":"))
    print(PARAMS_PATH, PARAMS_PATH.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
