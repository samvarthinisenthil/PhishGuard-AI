import json

from ai.llm_client import MockLLMClient
from ai.scenario_generator import generate_scenario


class PhishingSimulationWorkflow:
    """
    Coordinates scenario generation and validation.

    This version prepares a simulation package locally.
    It does not send emails or launch a campaign.
    """

    def __init__(self, llm_client=None):
        self.llm_client = llm_client or MockLLMClient()

    def create_simulation(self, role, topic, difficulty):
        scenario = generate_scenario(
            self.llm_client,
            role,
            topic,
            difficulty,
        )

        return {
            "status": "ready",
            "simulation": scenario,
            "delivery": {
                "platform": "GoPhish",
                "status": "not_started",
            },
        }


if __name__ == "__main__":

    workflow = PhishingSimulationWorkflow()

    result = workflow.create_simulation(
        role="Finance Employee",
        topic="Invoice notification",
        difficulty="Beginner",
    )

    print(json.dumps(result, indent=4))
