import pytest

from ai.llm_client import MockLLMClient
from ai.scenario_generator import generate_scenario


def test_valid_scenario():
    client = MockLLMClient()

    result = generate_scenario(
        client,
        "Finance Employee",
        "Invoice notification",
        "Beginner"
    )

    assert result["role"] == "Finance Employee"
    assert result["difficulty"] == "Beginner"
    assert "learning_objective" in result


def test_invalid_difficulty():
    client = MockLLMClient()

    with pytest.raises(ValueError):
        generate_scenario(
            client,
            "Finance Employee",
            "Test scenario",
            "Extreme"
        )


class UnsafeMockLLMClient:
    """Mock client that simulates an unsafe LLM response."""

    def generate_scenario(self, role, topic, difficulty):
        return {
            "role": role,
            "scenario": "Credential theft campaign",
            "difficulty": difficulty,
            "learning_objective": "Credential theft"
        }


def test_unsafe_scenario_rejected():
    client = UnsafeMockLLMClient()

    with pytest.raises(ValueError):
        generate_scenario(
            client,
            "Finance Employee",
            "Security awareness test",
            "Beginner"
        )