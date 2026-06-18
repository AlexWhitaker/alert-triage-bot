import logging
import os

logger = logging.getLogger(__name__)


class Config:
    SLACK_BOT_TOKEN = os.getenv("FIRST_RESPONDER_SLACK_BOT_TOKEN")
    SLACK_APP_TOKEN = os.getenv("FIRST_RESPONDER_SLACK_APP_TOKEN")
    JIRA_ALERT_CHANNEL_IDS = os.getenv("FIRST_RESPONDER_JIRA_ALERT_CHANNEL_IDS", "")
    DATADOG_ALERT_CHANNEL_IDS = os.getenv("FIRST_RESPONDER_DATADOG_ALERT_CHANNEL_IDS", "")

    @classmethod
    def validate(cls) -> None:
        missing = [
            name
            for name, val in [
                ("FIRST_RESPONDER_SLACK_BOT_TOKEN", cls.SLACK_BOT_TOKEN),
                ("FIRST_RESPONDER_SLACK_APP_TOKEN", cls.SLACK_APP_TOKEN),
                ("FIRST_RESPONDER_JIRA_ALERT_CHANNEL_IDS", cls.JIRA_ALERT_CHANNEL_IDS),
                ("FIRST_RESPONDER_DATADOG_ALERT_CHANNEL_IDS", cls.DATADOG_ALERT_CHANNEL_IDS),
            ]
            if not val
        ]
        if missing:
            raise ValueError(f"Missing required environment variables: {', '.join(missing)}")
