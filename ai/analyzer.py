class AwarenessAnalyzer:
    """
    Local security-awareness metrics analyzer.
    """

    def analyze(self, metrics):

        required = {
            "delivered",
            "opened",
            "training_page_visited",
            "reported",
            "training_completed",
        }

        missing = required - metrics.keys()

        if missing:
            raise ValueError(
                f"Missing metrics: {', '.join(sorted(missing))}"
            )

        delivered = metrics["delivered"]
        opened = metrics["opened"]
        visited = metrics["training_page_visited"]
        reported = metrics["reported"]
        completed = metrics["training_completed"]

        if delivered < 0:
            raise ValueError("Delivered count cannot be negative")

        if delivered == 0:
            return {
                "risk_level": "Unknown",
                "awareness_score": 0,
                "recommendation": "No training activity recorded.",
                "statistics": metrics,
            }

        # Convert counts into percentages.
        report_percentage = (reported / delivered) * 100
        completion_percentage = (completed / delivered) * 100

        # Reporting contributes 70% of the final score.
        # Training completion contributes 30%.
        awareness_score = (
            (report_percentage * 0.70)
            + (completion_percentage * 0.30)
        )

        awareness_score = round(
            min(max(awareness_score, 0), 100),
            2
        )

        # Risk classification
        if awareness_score >= 75:
            risk_level = "Low"
            recommendation = (
                "Good security awareness. "
                "Continue regular training."
            )

        elif awareness_score >= 50:
            risk_level = "Medium"
            recommendation = (
                "Improve suspicious-message "
                "recognition and reporting."
            )

        else:
            risk_level = "High"
            recommendation = (
                "Additional security-awareness "
                "training is recommended."
            )

        return {
            "risk_level": risk_level,
            "awareness_score": awareness_score,
            "recommendation": recommendation,
            "statistics": {
                "delivered": delivered,
                "opened": opened,
                "training_page_visited": visited,
                "reported": reported,
                "training_completed": completed,
            },
        }


if __name__ == "__main__":

    metrics = {
        "delivered": 100,
        "opened": 70,
        "training_page_visited": 30,
        "reported": 45,
        "training_completed": 40,
    }

    analyzer = AwarenessAnalyzer()

    result = analyzer.analyze(metrics)

    print("\nSecurity Awareness Analysis")
    print("===========================")
    print(f"Risk Level      : {result['risk_level']}")
    print(f"Awareness Score : {result['awareness_score']}%")
    print(f"Recommendation  : {result['recommendation']}")

    print("\nStatistics:")

    for key, value in result["statistics"].items():
        print(f"  {key}: {value}")