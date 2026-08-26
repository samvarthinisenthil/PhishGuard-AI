import pytest

from ai.campaign import CampaignBuilder


def test_campaign_creation():
    builder = CampaignBuilder()

    scenario = {
        "role": "Finance Employee",
        "scenario": "Invoice notification",
        "difficulty": "Beginner",
        "learning_objective": (
            "Identify suspicious communication indicators"
        ),
    }

    result = builder.create_campaign(
        scenario,
        "Finance Invoice Awareness Lab",
    )

    assert result["name"] == "Finance Invoice Awareness Lab"
    assert result["status"] == "draft"
    assert result["purpose"] == "Security awareness training"
    assert result["targeting"]["mode"] == "local_lab_only"
    assert result["targeting"]["recipients"] == []


def test_empty_campaign_name_rejected():
    builder = CampaignBuilder()

    scenario = {
        "role": "Finance Employee",
        "scenario": "Invoice notification",
        "difficulty": "Beginner",
        "learning_objective": (
            "Identify suspicious communication indicators"
        ),
    }

    with pytest.raises(ValueError):
        builder.create_campaign(scenario, "")
