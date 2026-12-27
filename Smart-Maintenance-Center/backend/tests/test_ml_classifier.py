"""Baseline v1 ML classifier: loading, prediction, failure safety.

The model is experimental (synthetic Arabic data). These tests pin
the safety contract: ML only suggests a category + confidence for
display; system rules keep deciding type/severity/priority, and a
model failure never blocks ticket submission.
"""

from app.ai import classifier
from helpers import login, make_customer


def test_model_loads_and_classifies_arabic_reports():
    assert classifier.warm_up() is True
    cases = {
        "يوجد تسرب مياه أسفل مغسلة الحمام والخلاط ينقط باستمرار": "Plumbing",
        "المكيف لا يبرد والهواء الخارج منه ساخن": "HVAC",
        "المصعد متوقف بين الأدوار وبابه لا يفتح": "Elevators",
        "تقشر الدهان في جدار غرفة المعيشة وظهرت بقع": "Painting",
    }
    for text, expected in cases.items():
        result = classifier.classify(text)
        assert result is not None, text
        assert result["category"] == expected, (text, result)
        assert result["category_ar"] == classifier.CATEGORY_AR[expected]
        assert 0.0 <= result["confidence"] <= 1.0
        assert result["model_version"] == "maintenance_classifier_v1"


def test_low_confidence_is_flagged_not_hidden():
    result = classifier.classify("فيه شيء غريب في الشقة ما أعرف وش هو بالضبط")
    assert result is not None
    assert result["low_confidence"] == (
        result["confidence"] < classifier.LOW_CONFIDENCE_THRESHOLD
    )


def test_model_failure_returns_none_and_never_raises(monkeypatch):
    monkeypatch.setattr(classifier, "_params", None)
    monkeypatch.setattr(classifier, "_load_failed", True)
    assert classifier.classify("تسرب مياه في الحمام") is None
    assert classifier.classify("") is None


def test_summary_shows_ml_but_rules_stay_authoritative(client, db_session):
    make_customer(db_session)
    headers = login(client, "cust1", "customer")
    response = client.post(
        "/api/tickets/analyze",
        json={"description": "يوجد شرر من المقبس في المطبخ منذ الصباح"},
        headers=headers,
    )
    assert response.status_code == 200, response.text
    summary = response.json()
    # ML suggestion is present for display...
    assert summary["ml_category"] in classifier.CATEGORY_AR
    assert summary["ml_category_ar"] == classifier.CATEGORY_AR[summary["ml_category"]]
    assert summary["ml_confidence"] is not None
    # ...while severity/priority still come from safety rules (critical).
    assert summary["severity"] == "critical"
    assert summary["priority"] == "urgent"
    assert summary["is_emergency"] is True


def test_ticket_submission_works_when_model_fails(client, db_session, monkeypatch):
    monkeypatch.setattr(classifier, "_params", None)
    monkeypatch.setattr(classifier, "_load_failed", True)
    make_customer(db_session)
    headers = login(client, "cust1", "customer")
    analyze = client.post(
        "/api/tickets/analyze",
        json={"description": "يوجد تسرب مياه واضح أسفل المغسلة في الحمام"},
        headers=headers,
    )
    assert analyze.status_code == 200, analyze.text
    assert analyze.json()["ml_category"] is None
    created = client.post(
        "/api/tickets",
        json={
            "description": "يوجد تسرب مياه واضح أسفل المغسلة في الحمام",
            "confirmed": True,
        },
        headers=headers,
    )
    assert created.status_code == 201, created.text


def test_lightweight_inference_matches_trained_model_probabilities():
    # Probabilities pinned from the trained .joblib pipeline
    # (predict_proba, classes order in the exported params); the
    # pure-Python runtime must reproduce them without scikit-learn.
    probabilities = classifier.predict_proba("المكيف لا يبرد والهواء ساخن")
    assert probabilities is not None and len(probabilities) == 8
    assert abs(sum(probabilities) - 1.0) < 1e-9
    result = classifier.classify("المكيف لا يبرد والهواء ساخن")
    assert result["category"] == "HVAC"
    assert abs(result["confidence"] - 0.5095) < 0.001
