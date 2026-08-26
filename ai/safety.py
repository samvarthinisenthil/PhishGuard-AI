DANGEROUS_REQUESTS = {
    "credential theft",
    "credential harvesting",
    "real password collection",
    "malware delivery",
    "ransomware",
    "keylogger",
    "steal credentials"
}


def validate_training_purpose(scenario):
    """Check that a scenario is intended for security awareness training."""

    text = " ".join(
        str(value).lower()
        for value in scenario.values()
    )

    for dangerous_request in DANGEROUS_REQUESTS:
        if dangerous_request in text:
            raise ValueError(
                f"Unsafe training request detected: {dangerous_request}"
            )

    return True