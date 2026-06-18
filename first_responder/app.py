from collections.abc import Callable
from dataclasses import dataclass

from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

from first_responder.helpers.ticket_helper import SecurityTicket
from first_responder.libs.config import Config
from first_responder.libs.logger import getLogger
from first_responder.modules.actions.action import Action
from first_responder.modules.actions.slack_actions import (
    SlackFindTicketThreadAction,
    SlackTestDMPromptAction,
)
from first_responder.modules.handlers.handlers import handle_datadog_alert, handle_jira_ticket
from first_responder.modules.handlers.interactive_messaging import (
    create_action_complete_blocks,
    create_alert_verification_blocks,
    create_context_request_blocks,
    create_context_submitted_blocks,
    create_direct_message_blocks,
    create_oncall_message_input_blocks,
    create_security_paged_blocks,
    create_unsure_followup_blocks,
    create_verification_confirmation_blocks,
    send_direct_message,
)
from first_responder.modules.parsers import (
    extract_jira_ticket,
    parse_datadog_detection,
)
from first_responder.modules.runbooks import Runbooks

logger = getLogger(__name__)

Config.validate()

app = App(token=Config.SLACK_BOT_TOKEN)
jira_alert_channel_ids = [ch.strip() for ch in Config.JIRA_ALERT_CHANNEL_IDS.split(",")]
datadog_alert_channel_ids = [ch.strip() for ch in Config.DATADOG_ALERT_CHANNEL_IDS.split(",")]

logger.info(f"Jira alert channel IDs: {jira_alert_channel_ids}")
logger.info(f"Datadog alert channel IDs: {datadog_alert_channel_ids}")


@dataclass
class SlackContext:
    slack_app: App
    slack_say: Callable
    slack_channel: str
    slack_ts: str | None = None
    response_url: str | None = None


def send_error_slack(context: dict, error: Exception, action: Action) -> None:
    error_message = "An error occurred while processing your request."
    try:
        context["slack_context"].slack_say(
            text=error_message, thread_ts=context["slack_context"].slack_ts
        )
        context["slack_context"].slack_app.client.reactions_add(
            channel=context["slack_context"].slack_channel,
            timestamp=context["slack_context"].slack_ts,
            name="warning",
        )
        logger.error(f"Error in action execution {action.__class__.__name__}: {error}")
    except Exception as e:
        logger.error(f"Failed to send error message to Slack: {e}")


@app.event("message")
def handle_messages(event, say):
    channel = event.get("channel")
    bot_name = event.get("bot_profile", {}).get("name")
    context = {
        "slack_context": SlackContext(
            slack_app=app, slack_say=say, slack_channel=channel, slack_ts=event["ts"]
        )
    }
    actions = []

    if bot_name == "Jira Cloud" and channel in jira_alert_channel_ids:
        logger.info("Processing message from Jira bot")
        blocks = event.get("blocks")
        if blocks:
            message = blocks[0].get("text")
            if isinstance(message, dict):
                message = message.get("text")
            ticket_id = extract_jira_ticket(message)
            ticket = SecurityTicket({"ticket_id": ticket_id})
            actions = handle_jira_ticket(ticket)

    elif bot_name == "Datadog" and channel in datadog_alert_channel_ids:
        logger.info("Processing message from Datadog bot")
        attachments = event.get("attachments")
        if attachments:
            datadog_args = parse_datadog_detection(attachments[0])
            logger.info(f"Datadog args: {datadog_args}")
            actions = handle_datadog_alert(datadog_args)

    for action in actions:
        try:
            action.execute(context)
        except Exception as e:
            send_error_slack(context, e, action)


@app.event("app_mention")
def handle_mention(event, say):
    say(f"Hi <@{event['user']}>!")


@app.event("reaction_added")
def handle_reaction(event, say):
    channel = event.get("item", {}).get("channel")
    if channel in jira_alert_channel_ids + datadog_alert_channel_ids:
        reaction = event.get("reaction")
        user = event.get("user")

        if reaction in Runbooks:
            say(text=Runbooks[reaction], thread_ts=event["item"]["ts"])

        if reaction == "securifriend":
            say(text=f"Hi <@{user}>, First Responder here!", thread_ts=event["item"]["ts"])

        if reaction == "test_dm":
            action = SlackTestDMPromptAction(channel)
            action.execute(
                {
                    "slack_context": SlackContext(
                        slack_app=app,
                        slack_say=say,
                        slack_channel=channel,
                        slack_ts=event["item"]["ts"],
                    )
                }
            )


@app.command("/firstresponder")
@app.command("/stagfirstresponder")
def handle_command(ack, command, say):
    ack()
    try:
        raw_text = command.get("text", "").strip().replace("*", "")
        command_parts = [part.strip().lower() for part in raw_text.split() if part.strip()]

        if not command_parts:
            say(
                text=f"Hi <@{command['user_id']}>! I'm the First Responder bot. Type `/firstresponder help` for available commands.",
                response_type="ephemeral",
            )
            return

        command_type = command_parts[0]
        logger.info(f"Processing command: {command_type}")

        if command_type == "help":
            say(
                text=(
                    "*First Responder Bot Help*\n"
                    "Available commands:\n"
                    "• `/firstresponder help` — Show this help message\n"
                    "• `/firstresponder test` — Test the alert verification workflow\n"
                    "• `/firstresponder test DM` — Test sending a custom message to a user\n"
                    "• `/firstresponder find <TICKET-ID>` — Find thread for a specific ticket"
                ),
                response_type="ephemeral",
            )
            return

        if command_type == "test":
            if len(command_parts) > 1 and command_parts[1] == "dm":
                action = SlackTestDMPromptAction(command["user_id"])
                action.execute(
                    {
                        "slack_context": SlackContext(
                            slack_app=app,
                            slack_say=say,
                            slack_channel=command["user_id"],
                            slack_ts=None,
                        )
                    }
                )
            return

        if command_type == "find":
            if len(command_parts) < 2:
                say(
                    text="Please provide a ticket number (e.g., `/firstresponder find SEC-123`)",
                    response_type="ephemeral",
                )
                return

            ticket_id = command_parts[1].upper()
            action = SlackFindTicketThreadAction(ticket_id)
            try:
                action.execute(
                    {
                        "slack_context": SlackContext(
                            slack_app=app,
                            slack_say=say,
                            slack_channel=jira_alert_channel_ids[0],
                            slack_ts=None,
                        ),
                        "user_id": command["user_id"],
                    }
                )
            except Exception as e:
                logger.error(f"Error executing find action: {e}", exc_info=True)
                say(
                    text="Sorry, there was an error processing your command.",
                    response_type="ephemeral",
                )
            return

        say(
            text="Unknown command. Type `/firstresponder help` for available commands.",
            response_type="ephemeral",
        )

    except Exception as e:
        logger.error(f"Error handling command: {e}", exc_info=True)
        say(text="Sorry, there was an error processing your command.", response_type="ephemeral")


@app.action("alert_verify_yes")
def handle_yes_verification(ack, body, respond):
    ack()
    metadata = body.get("message", {}).get("metadata", {})
    alert_info = metadata.get("event_payload", {}).get("alert_info")
    if not alert_info:
        logger.error("Could not find alert_info in message metadata")
        return
    respond(
        {
            "blocks": create_context_request_blocks(),
            "metadata": {
                "event_type": "context_request",
                "event_payload": {"alert_info": alert_info},
            },
        }
    )


@app.action("alert_verify_no")
def handle_no_verification(ack, body, respond):
    ack()
    metadata = body.get("message", {}).get("metadata", {})
    alert_info = metadata.get("event_payload", {}).get("alert_info")
    respond(
        {
            "blocks": create_verification_confirmation_blocks(),
            "metadata": {
                "event_type": "context_request",
                "event_payload": {"alert_info": alert_info},
            },
        }
    )


@app.action("go_back_to_verification")
def handle_go_back(ack, body, respond):
    ack()
    metadata = body.get("message", {}).get("metadata", {})
    alert_info = metadata.get("event_payload", {}).get("alert_info")
    respond(
        {
            "blocks": create_alert_verification_blocks(alert_info),
            "metadata": {
                "event_type": "context_request",
                "event_payload": {"alert_info": alert_info},
            },
        }
    )


@app.action("submit_context")
def handle_context_submission(ack, body, respond):
    ack()
    context = body["state"]["values"]["context_input"]["context_submitted"]["value"]
    metadata = body.get("message", {}).get("metadata", {})
    alert_info = metadata.get("event_payload", {}).get("alert_info")
    respond(
        {
            "blocks": create_context_submitted_blocks(context),
            "metadata": {
                "event_type": "context_submitted",
                "event_payload": {"alert_info": alert_info},
            },
        }
    )


@app.action("page_security_now")
def handle_certain_confirmation(ack, body, respond):
    ack()
    metadata = body.get("message", {}).get("metadata", {})
    alert_info = metadata.get("event_payload", {}).get("alert_info")
    respond(
        {
            "blocks": create_security_paged_blocks(),
            "metadata": {
                "event_type": "context_submitted",
                "event_payload": {"alert_info": alert_info},
            },
        }
    )


@app.action("alert_confirm_unsure")
def handle_unsure_confirmation(ack, body, respond):
    ack()
    metadata = body.get("message", {}).get("metadata", {})
    alert_info = metadata.get("event_payload", {}).get("alert_info")
    respond(
        {
            "blocks": create_unsure_followup_blocks(),
            "metadata": {
                "event_type": "unsure_followup",
                "event_payload": {"alert_info": alert_info},
            },
        }
    )


@app.action("no_immediate_action")
def handle_no_immediate_action(ack, body, respond):
    ack()
    metadata = body.get("message", {}).get("metadata", {})
    alert_info = metadata.get("event_payload", {}).get("alert_info")
    respond(
        {
            "blocks": create_action_complete_blocks(),
            "metadata": {
                "event_type": "action_complete",
                "event_payload": {"alert_info": alert_info},
            },
        }
    )


@app.action("preview_oncall_message")
def handle_preview_message(ack, body, respond):
    ack()
    message = body["state"]["values"]["oncall_message_input"]["oncall_message_submitted"]["value"]
    respond({"blocks": create_direct_message_blocks(message), "replace_original": False})


@app.action("edit_oncall_message")
def handle_edit_message(ack, body, respond):
    ack()
    respond({"blocks": create_oncall_message_input_blocks(), "replace_original": True})


@app.action("send_oncall_message")
def handle_send_message(ack, body, respond):
    ack()
    message = body["state"]["values"]["oncall_message_input"]["oncall_message_submitted"]["value"]
    actions = send_direct_message(body["user"]["id"], message)
    for action in actions:
        action.execute(
            {
                "slack_context": SlackContext(
                    slack_app=app,
                    slack_say=respond,
                    slack_channel=body["user"]["id"],
                    slack_ts=None,
                )
            }
        )
    respond({"text": "Message sent!", "replace_original": True})


if __name__ == "__main__":
    handler = SocketModeHandler(app, Config.SLACK_APP_TOKEN)
    handler.start()
