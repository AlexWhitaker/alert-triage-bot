def create_alert_verification_blocks(alert_info: str) -> list[dict]:
    return [
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": (
                    f"Hey, this is First Responder :wave:\n\n"
                    f"The Security Team was alerted due to the following activity. "
                    f"We would appreciate if you could review this and answer:\n\n"
                    f"*Alert Information*:\n{alert_info}\n\n"
                    f"Was this your activity?"
                ),
            },
        },
        {
            "type": "actions",
            "block_id": "alert_verification",
            "elements": [
                {
                    "type": "button",
                    "text": {"type": "plain_text", "text": "Yes", "emoji": True},
                    "style": "primary",
                    "value": "yes",
                    "action_id": "alert_verify_yes",
                },
                {
                    "type": "button",
                    "text": {"type": "plain_text", "text": "No", "emoji": True},
                    "style": "danger",
                    "value": "no",
                    "action_id": "alert_verify_no",
                },
            ],
        },
    ]


def create_context_request_blocks() -> list[dict]:
    return [
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": (
                    "Thank you for confirming!\n\nPlease provide context about the activities you were performing "
                    "related to this alert. If applicable, include a Jira ticket or incident number:"
                ),
            },
        },
        {
            "type": "input",
            "block_id": "context_input",
            "element": {
                "type": "plain_text_input",
                "action_id": "context_submitted",
                "multiline": True,
                "placeholder": {
                    "type": "plain_text",
                    "text": "Enter context related to this alert",
                },
            },
            "label": {"type": "plain_text", "text": "Context", "emoji": True},
        },
        {
            "type": "actions",
            "elements": [
                {
                    "type": "button",
                    "text": {"type": "plain_text", "text": "Submit", "emoji": True},
                    "style": "primary",
                    "action_id": "submit_context",
                },
                {
                    "type": "button",
                    "text": {"type": "plain_text", "text": "Go Back", "emoji": True},
                    "action_id": "go_back_to_verification",
                },
            ],
        },
    ]


def create_verification_confirmation_blocks() -> list[dict]:
    return [
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": (
                    "Please select *Investigate Immediately* if you are certain this was not your activity or "
                    "believe this requires an immediate security investigation. If you are unsure, select "
                    "*I'm Unsure* and an on-call security engineer will investigate during business hours."
                ),
            },
        },
        {
            "type": "actions",
            "block_id": "alert_confirmation",
            "elements": [
                {
                    "type": "button",
                    "text": {
                        "type": "plain_text",
                        "text": "Investigate Immediately",
                        "emoji": True,
                    },
                    "style": "danger",
                    "value": "certain",
                    "action_id": "page_security_now",
                },
                {
                    "type": "button",
                    "text": {"type": "plain_text", "text": "I'm Unsure", "emoji": True},
                    "value": "unsure",
                    "action_id": "alert_confirm_unsure",
                },
                {
                    "type": "button",
                    "text": {"type": "plain_text", "text": "Go Back", "emoji": True},
                    "value": "go_back",
                    "action_id": "go_back_to_verification",
                },
            ],
        },
    ]


def create_unsure_followup_blocks() -> list[dict]:
    return [
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": (
                    "Thank you for your response. A security engineer will investigate during normal business hours. "
                    "If you have additional information, please provide it below.\n\n"
                    "If you believe this requires an immediate investigation, click *Page Security Now*."
                ),
            },
        },
        {
            "type": "input",
            "block_id": "unsure_context_input",
            "element": {
                "type": "plain_text_input",
                "action_id": "unsure_context_submitted",
                "multiline": True,
                "placeholder": {
                    "type": "plain_text",
                    "text": "Please provide any additional information here.",
                },
            },
            "label": {"type": "plain_text", "text": "Additional Context", "emoji": True},
        },
        {
            "type": "actions",
            "block_id": "unsure_followup",
            "elements": [
                {
                    "type": "button",
                    "text": {"type": "plain_text", "text": "Page Security Now", "emoji": True},
                    "style": "danger",
                    "value": "page_now",
                    "action_id": "page_security_now",
                },
                {
                    "type": "button",
                    "text": {"type": "plain_text", "text": "Done", "emoji": True},
                    "value": "done",
                    "action_id": "no_immediate_action",
                },
            ],
        },
    ]


def create_action_complete_blocks() -> list[dict]:
    return [
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": "Thank you for your response. A security engineer will investigate during normal business hours and contact you if needed.",
            },
        }
    ]


def create_context_submitted_blocks(context: str) -> list[dict]:
    return [
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": (
                    f"Thank you for providing context. If you have further questions, please reach out in #security "
                    f"or message @security-on-call.\n\nYour response has been recorded:\n\n{context}"
                ),
            },
        }
    ]


def create_security_paged_blocks() -> list[dict]:
    return [
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": "Thank you for confirming. The security team has been paged and will investigate immediately.",
            },
        }
    ]


def create_oncall_message_input_blocks() -> list[dict]:
    return [
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": "Please enter the message you would like to send to the user:",
            },
        },
        {
            "type": "input",
            "block_id": "oncall_message_input",
            "element": {
                "type": "plain_text_input",
                "action_id": "oncall_message_submitted",
                "multiline": True,
                "placeholder": {"type": "plain_text", "text": "Enter your message here"},
            },
            "label": {"type": "plain_text", "text": "Message", "emoji": True},
        },
        {
            "type": "actions",
            "elements": [
                {
                    "type": "button",
                    "text": {"type": "plain_text", "text": "Preview", "emoji": True},
                    "style": "primary",
                    "action_id": "preview_oncall_message",
                },
                {
                    "type": "button",
                    "text": {"type": "plain_text", "text": "Edit", "emoji": True},
                    "action_id": "edit_oncall_message",
                },
                {
                    "type": "button",
                    "text": {"type": "plain_text", "text": "Send", "emoji": True},
                    "style": "danger",
                    "action_id": "send_oncall_message",
                },
            ],
        },
    ]


def send_user_verification_message(user_id: str, alert_info: str):
    from first_responder.modules.actions.message_actions import SlackMessageAction

    return [
        SlackMessageAction(
            channel=user_id,
            blocks=create_alert_verification_blocks(alert_info),
            metadata={
                "event_type": "alert_verification",
                "event_payload": {"alert_info": alert_info},
            },
        )
    ]


def create_direct_message_blocks(message: str) -> list[dict]:
    return [{"type": "section", "text": {"type": "mrkdwn", "text": message}}]


def send_direct_message(user_id: str, message: str):
    from first_responder.modules.actions.message_actions import SlackMessageAction

    return [
        SlackMessageAction(
            channel=user_id,
            blocks=create_direct_message_blocks(message),
            metadata={"event_type": "direct_message", "event_payload": {"message": message}},
        )
    ]
