# security-alert-responder

A Slack Bolt application that acts as a first responder for security alerts. It listens for messages from Jira Cloud and Datadog bots in configured channels, routes alerts through handler logic, and drives an interactive user verification workflow.

## What it does

When a Datadog or Jira alert fires in a monitored Slack channel, the bot:

1. **Parses** the alert (source, severity, affected resource, user identity)
2. **Routes** it through a rule-based handler (AWS GuardDuty, Cisco Umbrella, etc.)
3. **Sends a direct message** to the affected user with interactive Yes/No verification buttons
4. **Escalates** based on the user's response — collects context, pages on-call, or closes out

The bot also handles slash commands for testing and thread lookup.

## Architecture

```
Slack channel (Datadog/Jira bot message)
        │
        ▼
  app.py (event listener)
        │
        ├── parsers.py       (extract alert info from message payload)
        ├── handlers/        (route by alert type → list of Actions)
        │   ├── aws.py       (GuardDuty + CloudTrail events)
        │   └── umbrella.py  (Cisco Umbrella DNS blocks)
        │
        └── actions/         (execute against Slack API)
            ├── slack_actions.py      (reactions, thread replies, DMs, thread search)
            └── message_actions.py    (rich block message posting)

Interactive UI:
  handlers/interactive_messaging.py  (all Slack block builders)
  helpers/ticket_helper.py           (Jira read/write)
```

## Setup

### Prerequisites

- Python 3.10+
- A Slack app with Socket Mode enabled ([Slack API docs](https://api.slack.com/apis/socket-mode))
- Bot token scopes: `channels:history`, `chat:write`, `reactions:write`, `reactions:read`, `users:read`
- App-level token scope: `connections:write`
- Jira API key for ticket lookup

### Installation

```bash
uv sync
# For dev/lint/test dependencies:
uv sync --group dev
```

### Configuration

Copy `.env.example` to `.env` and fill in your values:

```bash
cp .env.example .env
```

| Variable | Description |
|---|---|
| `FIRST_RESPONDER_SLACK_BOT_TOKEN` | Slack bot token (`xoxb-...`) |
| `FIRST_RESPONDER_SLACK_APP_TOKEN` | Slack app token for Socket Mode (`xapp-...`) |
| `FIRST_RESPONDER_JIRA_ALERT_CHANNEL_IDS` | Comma-separated Slack channel IDs for Jira alerts |
| `FIRST_RESPONDER_DATADOG_ALERT_CHANNEL_IDS` | Comma-separated Slack channel IDs for Datadog alerts |
| `JIRA_SERVER` | Jira instance URL (`https://<org>.atlassian.net`) |
| `JIRA_USER` | Atlassian account email |
| `JIRA_API_KEY` | Jira API token |
| `JIRA_PROJECT_KEY` | Project key for new tickets |

### Running

```bash
source .env  # or use direnv / python-dotenv
python -m first_responder.app
```

## Slash commands

| Command | Description |
|---|---|
| `/firstresponder help` | List available commands |
| `/firstresponder test DM` | Test the DM verification workflow |
| `/firstresponder find <TICKET-ID>` | Find the Slack thread for a given ticket ID |

## Jira ticket integration

`first_responder/helpers/ticket_helper.py` provides a `SecurityTicket` class that wraps the Jira REST API.

**Load an existing ticket by ID:**
```python
ticket = SecurityTicket({"ticket_id": "SEC-123"})
print(ticket.fields["status"])
```

**Create a new ticket:**
```python
ticket = SecurityTicket({
    "summary": "Suspicious login from unknown IP",
    "description": "GuardDuty finding — user authenticated from 1.2.3.4",
    "priority": "High",
    "Detection Source": "GuardDuty",
    "Severity Rating": "High",
})
print(ticket.ticket_id)   # e.g. "SEC-456"
```

**Update a ticket after investigation:**
```python
ticket.comment("Confirmed with user — legitimate travel.")
ticket.update_status("Done")
ticket.update_fields({"Analysis Result": "True Positive", "Event Types": ["authentication"]})
```

The four custom security fields (`Analysis Result`, `Event Types`, `Detection Source`, `Severity Rating`) map to Jira `customfield_11XXX` IDs that vary by instance. Override them with environment variables (see Configuration above).

## Logging

The bot uses a custom structured logger (`first_responder/libs/logger.py`) in place of a standard `basicConfig` call. By default it emits JSON with Datadog's reserved field names (`facility`, `level`, `timestamp`) so that log lines are automatically parsed and indexed by Datadog without needing a custom log pipeline. Switch to plain text for local development:

```bash
LOG_FORMAT=text python -m first_responder.app
```

| Variable | Default | Description |
|---|---|---|
| `LOG_FORMAT` | `json` | `json` for Datadog-compatible output, `text` for human-readable |
| `LOG_LEVEL` | `INFO` | Standard Python log level name |
| `LOG_TO_STD` | `true` | Set to `false` to suppress stdout |

## Adding a new alert handler

1. Create `first_responder/modules/handlers/<source>.py`
2. Implement `handle_datadog_<source>_alert(datadog_args) -> List[Action]`
3. Register it in `handlers/handlers.py` under `handle_datadog_alert`'s rules dict

## Running tests

```bash
uv run pytest
```

## User verification flow

```
Alert fires in Slack
       │
       ▼
DM to affected user: "Was this you?"
       │
   Yes ─────────────────────────────► Collect context → record and close
       │
    No ▼
  "Investigate Immediately" or "I'm Unsure"
       │                       │
       ▼                       ▼
  Page on-call          Schedule next-business-hours review
```
