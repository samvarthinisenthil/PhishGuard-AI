from ai.workflow import PhishingSimulationWorkflow


def test_workflow_creates_simulation():
    workflow = PhishingSimulationWorkflow()

    result = workflow.create_simulation(
        "Finance Employee",
        "Invoice notification",
        "Beginner",
    )

    assert result["status"] == "ready"
    assert result["simulation"]["role"] == "Finance Employee"
    assert result["simulation"]["scenario"] == "Invoice notification"
    assert result["simulation"]["difficulty"] == "Beginner"
    assert result["delivery"]["platform"] == "GoPhish"
    assert result["delivery"]["status"] == "not_started"


def test_workflow_rejects_invalid_difficulty():
    workflow = PhishingSimulationWorkflow()

    try:
        workflow.create_simulation(
            "Finance Employee",
            "Invoice notification",
            "Extreme",
        )
        assert False, "Expected ValueError"
    except ValueError:
        assert True
