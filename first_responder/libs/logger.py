"""
Structured logging for the first-responder bot.

Outputs Datadog-compatible JSON by default (LOG_FORMAT=json) so log lines are
automatically parsed and indexed by Datadog without a custom pipeline — fields
like `facility`, `level`, and `timestamp` map directly to Datadog's reserved
attributes. Set LOG_FORMAT=text for local development.

    LOG_LEVEL   — default INFO
    LOG_FORMAT  — "json" (default) or "text"
    LOG_TO_STD  — set to "false" to suppress stdout output
"""

import logging
import os
import sys

_SYSLOG_LEVELS = {
    logging.CRITICAL: 2,
    logging.ERROR: 3,
    logging.WARNING: 4,
    logging.INFO: 6,
    logging.DEBUG: 7,
}

LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO").upper()
LOG_FORMAT = os.environ.get("LOG_FORMAT", "json").strip().lower()
LOG_TO_STD = os.environ.get("LOG_TO_STD", "true").lower() not in {"false", "0", "no", "n", "f"}


def _build_json_formatter():
    try:
        from pythonjsonlogger import jsonlogger

        class DatadogJsonFormatter(jsonlogger.JsonFormatter):
            def add_fields(self, log_record, record, message_dict):
                super().add_fields(log_record, record, message_dict)
                log_record["timestamp"] = int(record.created * 1000)
                log_record["level"] = _SYSLOG_LEVELS.get(record.levelno, record.levelno)
                log_record["level_name"] = record.levelname
                log_record["facility"] = record.name
                log_record["file"] = record.pathname
                log_record["line"] = record.lineno
                log_record["pid"] = record.process
                log_record.pop("levelname", None)
                log_record.pop("name", None)

        return DatadogJsonFormatter("%(message)s")
    except ImportError:
        return None


def _configure_root():
    handler = logging.StreamHandler(sys.stdout)

    json_formatter = _build_json_formatter() if LOG_FORMAT == "json" else None
    if json_formatter:
        handler.setFormatter(json_formatter)
    else:
        handler.setFormatter(
            logging.Formatter(
                fmt="[%(asctime)s.%(msecs)03d] %(name)s [pid:%(process)s] - %(levelname)s - %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
        )

    root = logging.getLogger()
    root.setLevel(getattr(logging, LOG_LEVEL, logging.INFO))
    if LOG_TO_STD and not root.handlers:
        root.addHandler(handler)


_configure_root()


def getLogger(name: str) -> logging.Logger:
    """Return a named logger configured by the root handler above."""
    return logging.getLogger(name)
