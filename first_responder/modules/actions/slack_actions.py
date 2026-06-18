import logging

from slack_sdk.errors import SlackApiError

from first_responder.modules.actions.action import Action
from first_responder.modules.handlers.interactive_messaging import (
    create_oncall_message_input_blocks,
)

logger = logging.getLogger(__name__)


class SlackReactionAddAction(Action):
    def __init__(self, reaction: str):
        self.reaction = reaction

    def execute(self, context: dict):
        slack_context = context.get("slack_context")
        if slack_context and self.reaction:
            try:
                slack_context.slack_app.client.reactions_add(
                    channel=slack_context.slack_channel,
                    timestamp=slack_context.slack_ts,
                    name=self.reaction,
                )
            except Exception as e:
                logger.error(f"Failed to add Slack reaction: {e}")
                raise
        else:
            raise ValueError("Missing required fields in context or action_data")


class SlackThreadReplyAction(Action):
    def __init__(self, message: str):
        self.message = message

    def execute(self, context: dict):
        slack_context = context.get("slack_context")
        if slack_context and self.message:
            try:
                slack_context.slack_say(text=self.message, thread_ts=slack_context.slack_ts)
            except Exception as e:
                logger.error(f"Failed to send Slack thread reply: {e}")
                raise
        else:
            raise ValueError("Missing required fields in context or action_data")


class SlackFindTicketThreadAction(Action):
    """Search a Slack channel's history for a Jira Cloud bot message containing a given ticket ID
    and return an ephemeral permalink to the thread."""

    def __init__(self, ticket_id: str):
        self.ticket_id = ticket_id

    def execute(self, context: dict):
        slack_context = context.get("slack_context")
        if not slack_context:
            raise ValueError("Missing slack context")

        try:
            result = slack_context.slack_app.client.conversations_history(
                channel=slack_context.slack_channel, limit=1000
            )

            found_message = None
            while True:
                for message in result["messages"]:
                    bot_profile = message.get("bot_profile", {})
                    message_text = message.get("text", "")
                    if bot_profile.get("name") == "Jira Cloud" and self.ticket_id in message_text:
                        found_message = message
                        break

                if found_message or not result.get("has_more"):
                    break

                next_cursor = result.get("response_metadata", {}).get("next_cursor")
                if next_cursor:
                    result = slack_context.slack_app.client.conversations_history(
                        channel=slack_context.slack_channel,
                        cursor=next_cursor,
                        limit=1000,
                    )

            if found_message:
                thread_ts = found_message.get("thread_ts", found_message["ts"])
                permalink = slack_context.slack_app.client.chat_getPermalink(
                    channel=slack_context.slack_channel,
                    message_ts=found_message["ts"],
                )["permalink"]
                if "?thread_ts=" not in permalink:
                    permalink = f"{permalink}?thread_ts={thread_ts}"

                slack_context.slack_app.client.chat_postEphemeral(
                    channel=slack_context.slack_channel,
                    user=context.get("user_id"),
                    text=f"Found thread for {self.ticket_id}: {permalink}",
                )
            else:
                slack_context.slack_app.client.chat_postEphemeral(
                    channel=slack_context.slack_channel,
                    user=context.get("user_id"),
                    text=f"No thread found for {self.ticket_id} in this channel",
                )

        except SlackApiError as e:
            logger.error(f"Slack API error finding ticket thread: {e}", exc_info=True)
            slack_context.slack_app.client.chat_postEphemeral(
                channel=slack_context.slack_channel,
                user=context.get("user_id"),
                text=f"Error finding thread for {self.ticket_id}: {e!s}",
            )
        except Exception as e:
            logger.error(f"Error finding ticket thread: {e}", exc_info=True)
            slack_context.slack_app.client.chat_postEphemeral(
                channel=slack_context.slack_channel,
                user=context.get("user_id"),
                text=f"Error finding thread for {self.ticket_id}. Please try again.",
            )


class SlackTestDMPromptAction(Action):
    def __init__(self, channel: str):
        self.channel = channel

    def execute(self, context: dict):
        slack_context = context.get("slack_context")
        if slack_context:
            try:
                slack_context.slack_app.client.chat_postMessage(
                    channel=self.channel,
                    blocks=create_oncall_message_input_blocks(),
                    text="First Responder Test DM Setup",
                )
            except Exception as e:
                logger.error(f"Failed to send test DM prompt: {e}")
                raise
