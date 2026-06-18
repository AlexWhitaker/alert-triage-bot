import logging
from typing import Any

from first_responder.modules.actions.action import Action

logger = logging.getLogger(__name__)


class SlackMessageAction(Action):
    def __init__(
        self,
        channel: str,
        blocks: list[dict[str, Any]],
        metadata: dict[str, Any] = None,
    ):
        self.channel = channel
        self.blocks = blocks
        self.metadata = metadata or {}

    def execute(self, context: dict[str, Any]) -> None:
        slack_context = context["slack_context"]
        logger.info(
            "Posting Slack message",
            extra={"channel": self.channel, "event_type": self.metadata.get("event_type")},
        )
        try:
            fallback_text = self._get_fallback_text(self.blocks)
            response = slack_context.slack_app.client.chat_postMessage(
                channel=self.channel,
                blocks=self.blocks,
                text=fallback_text,
                metadata=self.metadata,
            )
            slack_context.slack_ts = response["ts"]
        except Exception as e:
            logger.error(
                "Failed to post Slack message", extra={"channel": self.channel, "error": str(e)}
            )
            raise

    def _get_fallback_text(self, blocks: list[dict[str, Any]]) -> str:
        text_parts = []
        for block in blocks:
            if block.get("type") == "section" and block.get("text", {}).get("text"):
                text_parts.append(block["text"]["text"])
        return "\n".join(text_parts)
