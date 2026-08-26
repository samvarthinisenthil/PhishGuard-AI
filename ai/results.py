import json
from datetime import datetime, timezone


ALLOWED_EVENTS = {
    "delivered",
    "opened",
    "training_page_visited",
    "reported",
    "training_completed",
}


class ResultCollector:
    """
    Collects security-awareness training events.

    No passwords or credential values are stored.
    """

    def __init__(self):
        self.events = []

    def record_event(self, campaign_id, event_type):
        if event_type not in ALLOWED_EVENTS:
            raise ValueError(f"Invalid event type: {event_type}")

        event = {
            "campaign_id": campaign_id,
            "event": event_type,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        self.events.append(event)

        return event

    def get_events(self):
        return list(self.events)

    def get_metrics(self):
        metrics = {
            "delivered": 0,
            "opened": 0,
            "training_page_visited": 0,
            "reported": 0,
            "training_completed": 0,
        }

        for event in self.events:
            event_type = event["event"]

            if event_type in metrics:
                metrics[event_type] += 1

        return metrics


if __name__ == "__main__":

    collector = ResultCollector()

    campaign_id = "local-lab-demo"

    collector.record_event(campaign_id, "delivered")
    collector.record_event(campaign_id, "opened")
    collector.record_event(campaign_id, "training_page_visited")
    collector.record_event(campaign_id, "reported")
    collector.record_event(campaign_id, "training_completed")

    print(json.dumps(collector.get_metrics(), indent=4))
