import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from first_responder.modules.handlers.aws import handle_datadog_aws_alert
from first_responder.modules.parsers import DatadogArgs

guardduty_alert = DatadogArgs(
    datadog_title="AWS GuardDuty finding - Amazon S3 Public Anonymous Access was granted for the S3 bucket example-data-bucket-prod",
    datadog_title_link=None,
    datadog_output={
        "detail": {
            "severity": 8,
            "type": "Policy:S3/BucketAnonymousAccessGranted",
            "resource": {
                "s3BucketDetails": [
                    {
                        "arn": "arn:aws:s3:::example-data-bucket-prod",
                        "name": "example-data-bucket-prod",
                        "type": "Destination",
                    }
                ]
            },
        }
    },
    security_signal_link=None,
    related_logs_link=None,
)

cloudtrail_alert = DatadogArgs(
    datadog_title="AWS VPC Flow Log deleted",
    datadog_title_link=None,
    datadog_output={
        "userIdentity": {
            "arn": "arn:aws:sts::123456789012:assumed-role/AWSReservedSSO_platform-team_abc123/operator@example.com",
            "type": "AssumedRole",
        },
        "eventName": "DeleteFlowLogs",
        "eventSource": "ec2.amazonaws.com",
    },
    security_signal_link=None,
    related_logs_link=None,
)


def _run(label, alert):
    print(f"\n{label}:")
    actions = handle_datadog_aws_alert(alert)
    for action in actions:
        print(f"  Action: {action.__class__.__name__}")
        if hasattr(action, "message"):
            print(f"  Message: {action.message}")
        if hasattr(action, "reaction"):
            print(f"  Reaction: {action.reaction}")


if __name__ == "__main__":
    _run("GuardDuty alert (S3 public access, severity 8)", guardduty_alert)
    _run("CloudTrail alert (VPC Flow Log deleted)", cloudtrail_alert)
