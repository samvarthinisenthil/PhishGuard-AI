import json
import uuid


class CampaignBuilder:
    """
    Builds a safe local phishing-awareness campaign configuration.

    This module only creates configuration data.
    It does not send emails or launch a campaign.
    """

    def create_campaign(
        self,
        scenario,
        campaign_name,
        sender_name="Security Awareness Team",
    ):
        if not isinstance(scenario, dict):
            raise ValueError("Scenario must be a dictionary")

        required_fields = {
            "role",
            "scenario",
            "difficulty",
            "learning_objective",
        }

        missing = required_fields - scenario.keys()

        if missing:
            raise ValueError(
                f"Missing scenario fields: {', '.join(sorted(missing))}"
            )

        if not campaign_name.strip():
            raise ValueError("Campaign name cannot be empty")

        campaign_id = str(uuid.uuid4())

        return {
            "campaign_id": campaign_id,
            "name": campaign_name,
            "sender_name": sender_name,
            "purpose": "Security awareness training",
            "scenario": scenario,
            "targeting": {
                "mode": "local_lab_only",
                "recipients": [],
            },
            "status": "draft",
        }


if __name__ == "__main__":

    builder = CampaignBuilder()

    scenario = {
        "role": "Finance Employee",
        "scenario": "Invoice notification",
        "difficulty": "Beginner",
        "learning_objective": (
            "Identify suspicious communication indicators"
        ),
    }

    campaign = builder.create_campaign(
        scenario,
        "Finance Invoice Awareness Lab",
    )

    print(json.dumps(campaign, indent=4))
