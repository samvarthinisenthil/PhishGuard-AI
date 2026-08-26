import pytest

from ai.results import ResultCollector


def test_record_event():

    collector = ResultCollector()

    event = collector.record_event(
        "campaign-001",
        "reported",
    )

    assert event["campaign_id"] == "campaign-001"
    assert event["event"] == "reported"
    assert "timestamp" in event


def test_metrics():

    collector = ResultCollector()

    collector.record_event("campaign-001", "delivered")
    collector.record_event("campaign-001", "opened")
    collector.record_event("campaign-001", "reported")
    collector.record_event("campaign-001", "reported")

    metrics = collector.get_metrics()

    assert metrics["delivered"] == 1
    assert metrics["opened"] == 1
    assert metrics["reported"] == 2


def test_invalid_event_rejected():

    collector = ResultCollector()

    with pytest.raises(ValueError):
        collector.record_event(
            "campaign-001",
            "password_captured",
        )
