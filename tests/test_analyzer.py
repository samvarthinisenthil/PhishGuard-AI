import pytest

from ai.analyzer import AwarenessAnalyzer


def test_high_awareness_score():

    analyzer = AwarenessAnalyzer()

    metrics = {
        "delivered": 100,
        "opened": 50,
        "training_page_visited": 80,
        "reported": 90,
        "training_completed": 85,
    }

    result = analyzer.analyze(metrics)

    assert result["risk_level"] == "Low"
    assert result["awareness_score"] >= 75


def test_low_awareness_score():

    analyzer = AwarenessAnalyzer()

    metrics = {
        "delivered": 100,
        "opened": 90,
        "training_page_visited": 10,
        "reported": 5,
        "training_completed": 5,
    }

    result = analyzer.analyze(metrics)

    assert result["risk_level"] == "High"
    assert result["awareness_score"] < 50


def test_missing_metrics_rejected():

    analyzer = AwarenessAnalyzer()

    metrics = {
        "delivered": 100,
        "opened": 50,
    }

    with pytest.raises(ValueError):
        analyzer.analyze(metrics)
