"""Severity classifier for log entries."""
from typing import List
from loglens.parser import LogEntry

LEVEL_KEYWORDS = {
    "FATAL": ["fatal", "critical", "panic", "exited with code 1", "out of memory", "segmentation fault"],
    "ERROR": ["error", "err ", "exception", "failed", "failure", "cannot", "unable to", "refused"],
    "WARN":  ["warn", "warning", "slow query", "retry", "degraded", "exceeded"],
    "INFO":  ["info", "started", "stopped", "connected", "listening", "loaded", "completed"],
    "DEBUG": ["debug", "trace", "verbose"],
}

LEVEL_ORDER = {"FATAL": 0, "ERROR": 1, "WARN": 2, "INFO": 3, "DEBUG": 4, None: 5}

class SeverityClassifier:
    """Classify log entries by severity level."""

    def classify(self, entries: List[LogEntry]) -> List[LogEntry]:
        """Assign severity level to each entry based on keywords."""
        for entry in entries:
            if entry.level:
                continue  # already classified (e.g., from structured format)
            entry.level = self._infer_level(entry.message)
        return entries

    def _infer_level(self, message: str) -> str:
        msg_lower = message.lower()
        for level, keywords in LEVEL_KEYWORDS.items():
            for kw in keywords:
                if kw.lower() in msg_lower:
                    return level
        return "INFO"  # default
