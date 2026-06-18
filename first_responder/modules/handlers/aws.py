import logging

from first_responder.modules.actions.action import Action
from first_responder.modules.actions.slack_actions import (
    SlackReactionAddAction,
    SlackThreadReplyAction,
)
from first_responder.modules.parsers import DatadogArgs

logger = logging.getLogger(__name__)


def handle_datadog_aws_alert(datadog_args: DatadogArgs) -> list[Action]:
    ret: list[Action] = [SlackReactionAddAction("aws")]

    if not datadog_args.datadog_output:
        ret.append(
            SlackThreadReplyAction(
                "*Unable to parse Datadog output:* Please manually investigate @security-on-call"
            )
        )
        ret.append(SlackReactionAddAction("warning"))
        return ret

    try:
        if "GuardDuty finding" in datadog_args.datadog_title:
            detail = datadog_args.datadog_output.get("detail", {})
            severity = detail.get("severity")
            finding_type = detail.get("type")
            resource = detail.get("resource", {})

            message = (
                f"*GuardDuty Finding Details:*\n"
                f"• Severity: {severity}\n"
                f"• Type: {finding_type}\n"
                f"• Resource: {resource}\n\n"
                f"Please review this GuardDuty finding and confirm if this was authorized activity."
            )
            ret.append(SlackThreadReplyAction(message))

            if severity and float(severity) >= 7.0:
                ret.append(SlackReactionAddAction("warning"))

        else:
            user_identity = datadog_args.datadog_output.get("userIdentity", {})
            user_arn = user_identity.get("arn", "")
            event_name = datadog_args.datadog_output.get("eventName")
            event_source = datadog_args.datadog_output.get("eventSource", "").replace(
                ".amazonaws.com", ""
            )

            if user_arn:
                message = (
                    f"*AWS API Action Details:*\n"
                    f"• Service: {event_source}\n"
                    f"• Action: {event_name}\n"
                    f"• Principal: {user_arn}\n\n"
                    f"Please verify if this was an authorized action."
                )
                ret.append(SlackThreadReplyAction(message))
            else:
                ret.append(
                    SlackThreadReplyAction(
                        "*Unable to identify principal:* Please manually investigate"
                    )
                )
                ret.append(SlackReactionAddAction("warning"))

    except Exception as e:
        logger.error(f"Error processing AWS alert: {e}")
        ret.append(
            SlackThreadReplyAction(
                "*Error processing alert:* Please manually respond @security-on-call"
            )
        )
        ret.append(SlackReactionAddAction("warning"))

    return ret
