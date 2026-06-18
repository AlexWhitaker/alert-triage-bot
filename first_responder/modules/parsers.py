import re
from dataclasses import dataclass
from typing import Any


@dataclass
class DatadogArgs:
    datadog_title: str
    datadog_output: dict[str, Any] | None = None
    datadog_url: str | None = None
    datadog_user: str | None = None
    datadog_title_link: str | None = None
    security_signal_link: str | None = None
    related_logs_link: str | None = None


def parse_datadog_detection(attachment: dict[str, Any]) -> DatadogArgs:
    title = attachment.get("title", "")
    output_text = attachment.get("text", "")

    parsed_output = None
    if output_text:
        import json

        try:
            parsed_output = json.loads(output_text)
        except (json.JSONDecodeError, TypeError):
            parsed_output = {"raw": output_text}

    return DatadogArgs(
        datadog_title=title,
        datadog_output=parsed_output,
        datadog_url=attachment.get("title_link"),
        datadog_user=attachment.get("author_name"),
    )


def extract_jira_ticket(message: str | None) -> str | None:
    if not message:
        return None
    match = re.search(r"([A-Z]+-\d+)", message)
    return match.group(1) if match else None
