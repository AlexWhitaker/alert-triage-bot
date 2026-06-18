import logging
import os
from typing import Any

from jira import JIRA, Issue

logger = logging.getLogger(__name__)

CUSTOM_FIELDS: dict[str, str] = {
    "Analysis Result": os.environ.get("JIRA_FIELD_ANALYSIS_RESULT", "customfield_11129"),
    "Event Types": os.environ.get("JIRA_FIELD_EVENT_TYPES", "customfield_11190"),
    "Detection Source": os.environ.get("JIRA_FIELD_DETECTION_SOURCE", "customfield_11131"),
    "Severity Rating": os.environ.get("JIRA_FIELD_SEVERITY_RATING", "customfield_11137"),
}
RESTRICTED_FIELDS: list[str] = ["priority", "resolution", "status", "assignee"]


def _get_jira_client() -> JIRA:
    return JIRA(
        server=os.environ["JIRA_SERVER"],
        basic_auth=(os.environ["JIRA_USER"], os.environ["JIRA_API_KEY"]),
    )


class SecurityTicket:
    """Generic security ticket wrapper over a Jira issue.

    Can either load an existing ticket by ID or create a new one from a field dict.
    """

    def __init__(self, args: dict[str, Any]) -> None:
        self.fields: dict[str, Any | None] = {
            "summary": None,
            "description": None,
            "status": None,
            "priority": None,
            "assignee": None,
            "reporter": None,
            "Analysis Result": None,
            "Event Types": None,
            "Detection Source": None,
            "Severity Rating": None,
            "labels": None,
        }
        self.issue: Issue | None = None
        self.ticket_id: str | None = None
        self._jira: JIRA = _get_jira_client()

        if args.get("ticket_id"):
            self.ticket_id = args["ticket_id"]
            self._populate_from_ticket_id()
        else:
            for field in self.fields:
                self.fields[field] = args.get(field)
            self._create_ticket()

    def _populate_from_ticket_id(self) -> None:
        try:
            self.issue = self._jira.issue(self.ticket_id)
            for field in self.fields:
                if field in CUSTOM_FIELDS:
                    self.fields[field] = self.issue.get_field(CUSTOM_FIELDS[field])
                else:
                    self.fields[field] = self.issue.get_field(field)
        except Exception as e:
            logger.error(f"Failed to fetch ticket {self.ticket_id}: {e}")
            raise

    def _create_ticket(self) -> None:
        project_key = os.environ["JIRA_PROJECT_KEY"]
        issue_type = os.environ.get("JIRA_ISSUE_TYPE", "Task")
        try:
            issue_dict: dict[str, Any] = {
                "project": {"key": project_key},
                "issuetype": {"name": issue_type},
            }
            for field, value in self.fields.items():
                if value is None:
                    continue
                if field in CUSTOM_FIELDS:
                    if isinstance(value, list):
                        issue_dict[CUSTOM_FIELDS[field]] = [{"value": v} for v in value]
                    else:
                        issue_dict[CUSTOM_FIELDS[field]] = {"value": value}
                elif field in RESTRICTED_FIELDS:
                    issue_dict[field] = {"name": value}
                else:
                    issue_dict[field] = value
            self.issue = self._jira.create_issue(fields=issue_dict)
            self.ticket_id = self.issue.key
        except Exception as e:
            logger.error(f"Failed to create ticket: {e}")
            raise

    def comment(self, comment: str) -> None:
        try:
            self._jira.add_comment(self.ticket_id, comment)
        except Exception as e:
            logger.error(f"Failed to add comment to {self.ticket_id}: {e}")
            raise

    def update_status(self, status: str) -> None:
        if not self.issue:
            raise ValueError("Issue not set")
        try:
            self._jira.transition_issue(issue=self.issue, transition=status)
        except Exception as e:
            logger.error(f"Failed to transition {self.ticket_id} to {status}: {e}")
            raise

    def update_assignee(self, assignee: str) -> None:
        if not self.issue:
            raise ValueError("Issue not set")
        try:
            self._jira.assign_issue(issue=self.issue, assignee=assignee)
            self.fields["assignee"] = assignee
        except Exception as e:
            logger.error(f"Failed to assign {self.ticket_id} to {assignee}: {e}")
            raise

    def update_fields(self, fields: dict[str, Any]) -> None:
        try:
            for field, value in fields.items():
                if field in CUSTOM_FIELDS:
                    if isinstance(value, list):
                        self.issue.update(
                            fields={CUSTOM_FIELDS[field]: [{"value": v} for v in value]}
                        )
                    else:
                        self.issue.update(fields={CUSTOM_FIELDS[field]: {"value": value}})
                elif field in RESTRICTED_FIELDS:
                    self.issue.update(fields={field: {"name": value}})
                else:
                    self.issue.update(fields={field: value})
                self.fields[field] = value
        except Exception as e:
            logger.error(f"Failed to update fields for {self.ticket_id}: {e}")
            raise
