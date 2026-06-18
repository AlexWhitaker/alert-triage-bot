from first_responder.modules.parsers import (
    DatadogArgs,
    extract_jira_ticket,
    parse_datadog_detection,
)


def test_extract_jira_ticket_standard():
    assert extract_jira_ticket("Alert for SEC-123 detected") == "SEC-123"


def test_extract_jira_ticket_none_on_no_match():
    assert extract_jira_ticket("No ticket here") is None


def test_extract_jira_ticket_none_on_empty():
    assert extract_jira_ticket(None) is None


def test_parse_datadog_detection_basic():
    attachment = {
        "title": "AWS GuardDuty finding: UnauthorizedAccess:IAMUser",
        "text": '{"detail": {"severity": 8.0, "type": "UnauthorizedAccess:IAMUser"}}',
        "title_link": "https://app.datadoghq.com/security/signal/123",
    }
    result = parse_datadog_detection(attachment)
    assert isinstance(result, DatadogArgs)
    assert result.datadog_title == "AWS GuardDuty finding: UnauthorizedAccess:IAMUser"
    assert result.datadog_output["detail"]["severity"] == 8.0
    assert result.datadog_url == "https://app.datadoghq.com/security/signal/123"


def test_parse_datadog_detection_unparseable_text():
    attachment = {"title": "Some Alert", "text": "not json"}
    result = parse_datadog_detection(attachment)
    assert result.datadog_output == {"raw": "not json"}


def test_parse_datadog_detection_no_text():
    attachment = {"title": "Some Alert"}
    result = parse_datadog_detection(attachment)
    assert result.datadog_output is None
