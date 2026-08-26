import json

from ai.llm_client import MockLLMClient


ALLOWED_DIFFICULTIES = {
    "Beginner",
    "Intermediate",
    "Advanced",
}


UNSAFE_KEYWORDS = {
    "malware",
    "ransomware",
    "credential theft",
    "steal password",
    "keylogger",
}


def validate_scenario(scenario):
    """
    Validate an AI-generated phishing-awareness scenario.
    """

    if not isinstance(scenario, dict):
        raise ValueError("Scenario must be a dictionary")

    required_fields = {
        "role",
        "scenario",
        "difficulty",
        "learning_objective",
    }

    missing_fields = required_fields - scenario.keys()

    if missing_fields:
        raise ValueError(
            f"Missing required fields: {', '.join(sorted(missing_fields))}"
        )

    if scenario["difficulty"] not in ALLOWED_DIFFICULTIES:
        raise ValueError("Invalid difficulty")

    text = " ".join(
        str(value).lower()
        for value in scenario.values()
    )

    for keyword in UNSAFE_KEYWORDS:
        if keyword in text:
            raise ValueError(
                f"Unsafe scenario detected: {keyword}"
            )

    return scenario


def generate_scenario(client, role, topic, difficulty):
    """
    Generate a scenario using the supplied LLM client
    and validate the result.
    """

    result = client.generate_scenario(
        role,
        topic,
        difficulty,
    )

    return validate_scenario(result)


if __name__ == "__main__":

    client = MockLLMClient()

    scenario = generate_scenario(
        client,
        "Finance Employee",
        "Invoice notification",
        "Beginner",
    )

    print(json.dumps(scenario, indent=4))