from __future__ import annotations

from fastapi.testclient import TestClient

from backend.database import count_documents, init_db
from backend.main import app
from backend.nlp_engine import nlp_engine


def test_nlp_engine_identifies_benefits_side_effects_and_cost() -> None:
    text = (
        "Ozempic lowered my HbA1c significantly with great weight loss. "
        "However, severe nausea persisted and insurance prior authorization denial left a $950 cash price."
    )
    res = nlp_engine.analyze(text, medicine_hint="Ozempic")
    assert "Semaglutide" in res.detected_medicines
    aspects = {a.aspect: a for a in res.aspects}
    assert aspects["benefits"].detected is True
    assert aspects["side_effects"].detected is True
    assert aspects["cost"].detected is True
    assert len(res.benefits_phrases) >= 1
    assert len(res.side_effect_phrases) >= 1
    assert len(res.cost_phrases) >= 1


def test_nlp_engine_positive_vs_negative_sentiment() -> None:
    pos = nlp_engine.analyze(
        "LDL cholesterol dropped by 48% and the generic copay is only $10 with zero side effects.",
        medicine_hint="Atorvastatin",
    )
    neg = nlp_engine.analyze(
        "Severe vomiting, intolerable GI distress, and $1200 unaffordable cash price forced discontinuation.",
        medicine_hint="Semaglutide",
    )
    assert pos.sentiment == "Positive"
    assert pos.sentiment_score > 0.2
    assert neg.sentiment == "Negative"
    assert neg.sentiment_score < -0.2


def test_api_dashboard_and_analyze_roundtrip() -> None:
    init_db()
    with TestClient(app) as client:
        health = client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["status"] == "healthy"

        model_info = client.get("/api/model-info")
        assert model_info.status_code == 200
        assert model_info.json()["cv_scores"]["sentiment_accuracy"] >= 0.7

        dash = client.get("/api/dashboard")
        assert dash.status_code == 200
        data = dash.json()
        assert data["kpis"]["total_documents"] >= 30
        assert len(data["medicines_summary"]) >= 6
        assert len(data["sentiment_trend"]) >= 3

        before_count = count_documents()
        resp = client.post(
            "/api/analyze",
            json={
                "medicine": "Metformin",
                "title": "Extended release tolerability note",
                "content": "Switching to extended-release metformin eliminated diarrhea, stabilized blood sugar, and costs $4 generic.",
                "source_type": "public_discussion",
                "source_name": "Pytest Suite",
                "save_to_db": True,
            },
        )
        assert resp.status_code == 200
        created = resp.json()["saved_document"]
        assert created is not None
        assert created["medicine"] == "Metformin"
        assert created["has_benefits"] is True
        assert count_documents() == before_count + 1

        # Clean up test record so database stays clean
        del_resp = client.delete(f"/api/documents/{created['id']}")
        assert del_resp.status_code == 200
        assert count_documents() == before_count
