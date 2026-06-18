import logging
from collections.abc import Callable

from first_responder.helpers.ticket_helper import SecurityTicket
from first_responder.modules.actions.action import Action
from first_responder.modules.handlers.aws import handle_datadog_aws_alert
from first_responder.modules.handlers.umbrella import (
    handle_datadog_umbrella_alert,
    handle_jira_umbrella_alert,
)
from first_responder.modules.parsers import DatadogArgs

logger = logging.getLogger(__name__)


def handle_datadog_alert(datadog_args: DatadogArgs) -> list[Action]:
    rules: dict[str, Callable[[DatadogArgs], list[Action]]] = {
        "Umbrella": handle_datadog_umbrella_alert,
        "AWS GuardDuty finding": handle_datadog_aws_alert,
        "AWS": handle_datadog_aws_alert,
    }
    for rule, handler in rules.items():
        if rule in datadog_args.datadog_title:
            return handler(datadog_args)
    return []


def handle_jira_ticket(ticket: SecurityTicket) -> list[Action]:
    rules: dict[str, Callable[[SecurityTicket], list[Action]]] = {
        "Umbrella": handle_jira_umbrella_alert,
    }
    for rule, handler in rules.items():
        if rule in (ticket.fields.get("summary") or ""):
            return handler(ticket)
    return []
