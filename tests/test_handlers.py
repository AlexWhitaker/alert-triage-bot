from first_responder.modules.actions.slack_actions import (
    SlackReactionAddAction,
    SlackThreadReplyAction,
)
from first_responder.modules.handlers.handlers import handle_datadog_alert
from first_responder.modules.parsers import DatadogArgs


def test_handle_datadog_alert_aws_guardduty():
    args = DatadogArgs(
        datadog_title="AWS GuardDuty finding: Recon:EC2/PortProbeUnprotectedPort",
        datadog_output={
            "detail": {
                "severity": 5.0,
                "type": "Recon:EC2/PortProbeUnprotectedPort",
                "resource": {"instanceDetails": {"instanceId": "i-0example"}},
            }
        },
    )
    actions = handle_datadog_alert(args)
    assert any(isinstance(a, SlackReactionAddAction) and a.reaction == "aws" for a in actions)
    assert any(isinstance(a, SlackThreadReplyAction) for a in actions)


def test_handle_datadog_alert_high_severity_adds_warning():
    args = DatadogArgs(
        datadog_title="AWS GuardDuty finding: CryptoCurrency:EC2/BitcoinTool.B",
        datadog_output={
            "detail": {"severity": 8.0, "type": "CryptoCurrency:EC2/BitcoinTool.B", "resource": {}}
        },
    )
    actions = handle_datadog_alert(args)
    warning_reactions = [
        a for a in actions if isinstance(a, SlackReactionAddAction) and a.reaction == "warning"
    ]
    assert len(warning_reactions) > 0


def test_handle_datadog_alert_no_match_returns_empty():
    args = DatadogArgs(datadog_title="Unrecognized Alert Type")
    actions = handle_datadog_alert(args)
    assert actions == []


def test_handle_datadog_alert_no_output_returns_warning():
    args = DatadogArgs(datadog_title="AWS GuardDuty finding: Something", datadog_output=None)
    actions = handle_datadog_alert(args)
    assert any(isinstance(a, SlackReactionAddAction) and a.reaction == "warning" for a in actions)
