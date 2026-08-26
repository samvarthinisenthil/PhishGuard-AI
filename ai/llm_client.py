import json
import os

from openai import OpenAI


class LLMClient:
    """Base interface for an LLM client."""

    def generate_scenario(self, role, topic, difficulty):
        raise NotImplementedError


class MockLLMClient(LLMClient):
    """Mock LLM used for local development and testing."""

    def generate_scenario(self, role, topic, difficulty):
        return {
            "role": role,
            "scenario": topic,
            "difficulty": difficulty,
            "learning_objective": (
                "Identify suspicious communication indicators"
            ),
        }


class OpenAIClient(LLMClient):
    """OpenAI-powered LLM client."""

    def __init__(self, model="gpt-5-mini"):
        api_key = os.getenv("OPENAI_API_KEY")

        if not api_key:
            raise RuntimeError(
                "OPENAI_API_KEY environment variable is not set."
            )

        self.client = OpenAI(api_key=api_key)
        self.model = model

    def generate_scenario(self, role, topic, difficulty):
        prompt = f"""
You are generating a cybersecurity awareness training scenario.

Role: {role}
Topic: {topic}
Difficulty: {difficulty}

Create a safe phishing-awareness training scenario.

Return ONLY valid JSON with these fields:
{{
    "role": "...",
    "scenario": "...",
    "difficulty": "...",
    "learning_objective": "..."
}}

The scenario must be designed for authorized security awareness
training and must not request real credentials, passwords, MFA codes,
financial information, or other sensitive personal information.
"""

        response = self.client.responses.create(
            model=self.model,
            input=prompt,
        )

        text = response.output_text.strip()

        try:
            result = json.loads(text)
        except json.JSONDecodeError as exc:
            raise ValueError(
                "LLM returned invalid JSON."
            ) from exc

        required_fields = {
            "role",
            "scenario",
            "difficulty",
            "learning_objective",
        }

        if not required_fields.issubset(result):
            raise ValueError(
                "LLM response is missing required fields."
            )

        return result
