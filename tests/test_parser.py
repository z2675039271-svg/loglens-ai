"""Tests for log parser."""
import pytest
from loglens.parser import LogParser, LogEntry

def test_parse_generic_lines():
    parser = LogParser()
    lines = [
        "2024-01-01 10:00:00 ERROR Connection refused",
        "2024-01-01 10:00:01 WARN Retry attempt 3",
        "2024-01-01 10:00:02 INFO Server started",
    ]
    entries = parser.parse_lines(lines)
    assert len(entries) == 3
    assert entries[0].level == "ERROR"
    assert entries[1].level == "WARN"
    assert entries[2].level == "INFO"
    assert "Connection refused" in entries[0].message

def test_parse_json_line():
    parser = LogParser()
    lines = ['{"timestamp": "2024-01-01T10:00:00", "level": "ERROR", "message": "Oops"}']
    entries = parser.parse_lines(lines)
    assert entries[0].level == "ERROR"
    assert "Oops" in entries[0].message

def test_infer_level():
    from loglens.classifier import SeverityClassifier
    clf = SeverityClassifier()
    assert clf._infer_level("Out of memory error") == "FATAL"
    assert clf._infer_level("connection failed") == "ERROR"
    assert clf._infer_level("slow query detected") == "WARN"
    assert clf._infer_level("user logged in") == "INFO"
