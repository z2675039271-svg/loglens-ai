"""Log file parser supporting multiple formats."""
import json
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List, Optional

# Namedtuple for parsed log entries
@dataclass
class LogEntry:
    timestamp: Optional[datetime]
    level: Optional[str]
    raw: str
    message: str
    source: Optional[str] = None

class LogParser:
    """Auto-detects and parses multiple log formats."""

    # Regex patterns for generic log formats
    PATTERNS = {
        "generic": re.compile(
            r"^\[?(?P<ts>\d{4}[-/]\d{2}[-/]\d{2}[T\s]\d{2}:\d{2}:\d{2}[^\]]*)\]?"
            r"\s*\[?(?P<level>TRACE|DEBUG|INFO|WARN|WARNING|ERROR|FATAL|CRITICAL|PANIC|EXCEPTION)\]?"
            r"\s*(?P<msg>.*)$",
            re.IGNORECASE,
        ),
        "nginx": re.compile(
            r'^(?P<ip>[\d.]+)\s+-\s+-\s+\[(?P<ts>[^\]]+)\]\s+'
            r'"(?P<request>[^"]+)"\s+(?P<status>\d+)\s+(?P<size>\d+)',
        ),
        "syslog": re.compile(
            r"^(?P<ts>\w{3}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2})\s+"
            r"(?P<host>\S+)\s+(?P<prog>\S+)(?:\[(?P<pid>\d+)\])?:\s*(?P<msg>.*)$",
        ),
        "json": re.compile(r"^\s*\{.*\}\s*$"),
    }

    LEVEL_KEYWORDS = {
        "fatal": "FATAL", "critical": "FATAL", "panic": "FATAL",
        "exception": "ERROR", "error": "ERROR", "err": "ERROR",
        "warn": "WARN", "warning": "WARN",
        "info": "INFO",
        "debug": "DEBUG", "trace": "DEBUG",
    }

    def parse_file(self, path: str) -> List[LogEntry]:
        """Read a log file and return parsed entries."""
        p = Path(path)
        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        return self.parse_lines(lines)

    def parse_lines(self, lines: List[str]) -> List[LogEntry]:
        """Parse a list of log lines, auto-detecting format."""
        format_hint = self._detect_format(lines)
        entries = []
        for raw in lines:
            raw = raw.strip()
            if not raw:
                continue
            entry = self._parse_line(raw, format_hint)
            entries.append(entry)
        return entries

    def _detect_format(self, lines: List[str]) -> str:
        """Detect the log format from the first non-empty lines."""
        for line in lines[:10]:
            if self.PATTERNS["json"].match(line):
                try:
                    json.loads(line)
                    return "json"
                except Exception:
                    pass
            if "nginx" in line.lower() or re.match(self.PATTERNS["nginx"].pattern, line):
                return "nginx"
            if re.match(self.PATTERNS["syslog"].pattern, line):
                return "syslog"
        return "generic"

    def _parse_line(self, raw: str, fmt: str) -> LogEntry:
        """Parse a single line based on detected format."""
        if fmt == "json":
            return self._parse_json(raw)
        elif fmt == "nginx":
            return self._parse_nginx(raw)
        elif fmt == "syslog":
            return self._parse_syslog(raw)
        else:
            return self._parse_generic(raw)

    def _parse_json(self, raw: str) -> LogEntry:
        try:
            obj = json.loads(raw)
            ts_str = obj.get("timestamp") or obj.get("time") or obj.get("@timestamp") or obj.get("date")
            level = (obj.get("level") or obj.get("severity") or obj.get("log.level") or "").upper()
            message = obj.get("message") or obj.get("msg") or obj.get("log") or str(obj)
            ts = None
            if ts_str:
                for fmt in ("%Y-%m-%dT%H:%M:%S.%fZ", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
                    try:
                        ts = datetime.strptime(ts_str[:19], fmt)
                        break
                    except Exception:
                        pass
            return LogEntry(timestamp=ts, level=level or None, raw=raw, message=message)
        except Exception:
            return self._parse_generic(raw)

    def _parse_nginx(self, raw: str) -> LogEntry:
        m = re.match(self.PATTERNS["nginx"].pattern, raw)
        if m:
            d = m.groupdict()
            ts_str = d.get("ts", "")
            ts = None
            try:
                ts = datetime.strptime(ts_str[:20], "%d/%b/%Y:%H:%M:%S")
            except Exception:
                pass
            status = d.get("status", "")
            level = "ERROR" if int(status or 0) >= 500 else "WARN" if int(status or 0) >= 400 else "INFO"
            return LogEntry(timestamp=ts, level=level, raw=raw, message=f"{d.get('request', '')} [{status}]")
        return self._parse_generic(raw)

    def _parse_syslog(self, raw: str) -> LogEntry:
        m = re.match(self.PATTERNS["syslog"].pattern, raw)
        if m:
            d = m.groupdict()
            ts_str = d.get("ts", "")
            ts = None
            try:
                ts = datetime.strptime(ts_str, "%b %d %H:%M:%S")
            except Exception:
                pass
            msg = d.get("msg", "")
            level = self._guess_level(msg)
            return LogEntry(timestamp=ts, level=level, raw=raw, message=msg, source=d.get("prog"))
        return self._parse_generic(raw)

    def _parse_generic(self, raw: str) -> LogEntry:
        m = re.match(self.PATTERNS["generic"].pattern, raw, re.IGNORECASE)
        if m:
            d = m.groupdict()
            ts_str = d.get("ts", "")
            level = (d.get("level") or "").upper()
            message = d.get("msg", "")
            ts = None
            if ts_str:
                for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M:%S"):
                    try:
                        ts = datetime.strptime(ts_str[:19], fmt)
                        break
                    except Exception:
                        pass
            return LogEntry(timestamp=ts, level=level or None, raw=raw, message=message)
        return LogEntry(timestamp=None, level=None, raw=raw, message=raw)

    def _guess_level(self, text: str) -> Optional[str]:
        t = text.lower()
        for kw, level in self.LEVEL_KEYWORDS.items():
            if kw in t:
                return level
        return None
