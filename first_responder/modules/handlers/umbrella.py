import logging

from first_responder.helpers.ticket_helper import SecurityTicket
from first_responder.modules.actions.action import Action
from first_responder.modules.actions.slack_actions import (
    SlackReactionAddAction,
    SlackThreadReplyAction,
)
from first_responder.modules.handlers.interactive_messaging import send_user_verification_message
from first_responder.modules.parsers import DatadogArgs

logger = logging.getLogger(__name__)


def handle_datadog_umbrella_alert(datadog_args: DatadogArgs) -> list[Action]:
    ret: list[Action] = [SlackReactionAddAction("umbrella")]

    if not datadog_args.datadog_output:
        ret.append(
            SlackThreadReplyAction("*Unable to parse Datadog output:* Please manually investigate")
        )
        return ret

    domain = datadog_args.datadog_output.get("domain", "unknown domain")
    category = datadog_args.datadog_output.get("category", "unknown category")
    user = datadog_args.datadog_output.get("user", "unknown user")

    alert_info = (
        f"*Cisco Umbrella DNS Block*\n• Domain: `{domain}`\n• Category: {category}\n• User: {user}"
    )

    if datadog_args.datadog_user:
        ret.extend(send_user_verification_message(datadog_args.datadog_user, alert_info))
    else:
        ret.append(
            SlackThreadReplyAction(
                f"*Umbrella DNS Block Detected*\n{alert_info}\n\nUnable to identify user for direct verification."
            )
        )

    return ret


def handle_jira_umbrella_alert(ticket: "SecurityTicket") -> list[Action]:
    ret: list[Action] = [SlackReactionAddAction("umbrella")]

    summary = ticket.fields.get("summary", "")
    description = ticket.fields.get("description", "")

    alert_info = f"*Ticket*: {ticket.ticket_id}\n*Summary*: {summary}"
    ret.append(SlackThreadReplyAction(f"Processing Umbrella alert from ticket:\n{alert_info}"))

    return ret
