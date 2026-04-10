"""LLM-powered log analyzer with rule-based fallback."""
import asyncio
import os
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional

try:
    import httpx
except ImportError:
    httpx = None

from loglens.parser import LogEntry
from loglens.classifier import SeverityClassifier, LEVEL_ORDER

@dataclass
class AnalysisResult:
    summary: str
    root_causes: List[str]
    suggestions: List[str]
    stats: Dict[str, Any]

class LLMAnalyzer:
    """Analyze log entries using LLM or rule-based fallback."""

    def __init__(self, config: dict):
        self.config = config
        llm_cfg = config.get("llm", {})
        self.provider = llm_cfg.get("provider", "ollama")
        self.model = llm_cfg.get("model", os.getenv("LOGLENS_MODEL", "qwen2.5:7b"))
        self.api_base = llm_cfg.get("api_base", os.getenv("LOGLENS_API_BASE", "http://localhost:11434/v1"))
        self.api_key = llm_cfg.get("api_key", os.getenv("LOGLENS_API_KEY", ""))
        self.max_entries = config.get("analysis", {}).get("max_entries", 500)

    async def analyze_entries(self, entries: List[LogEntry], config: dict) -> AnalysisResult:
        """Main analysis entry point."""
        # Deduplicate and cap
        seen, unique = set(), []
        for e in entries:
            if e.raw not in seen:
                seen.add(e.raw)
                unique.append(e)
        entries = unique[:self.max_entries]

        stats = self._compute_stats(entries)

        # Try LLM first
        if httpx:
            try:
                return await self._llm_analyze(entries, stats)
            except Exception:
                pass
        return self._rule_based_analyze(entries, stats)

    def _compute_stats(self, entries: List[LogEntry]) -> Dict[str, Any]:
        counts = {"FATAL": 0, "ERROR": 0, "WARN": 0, "INFO": 0, "DEBUG": 0, None: 0}
        for e in entries:
            counts[e.level] = counts.get(e.level, 0) + 1
        times = [e.timestamp for e in entries if e.timestamp]
        return {
            "total": len(entries),
            "by_level": {k: v for k, v in counts.items() if v > 0},
            "time_range": {
                "start": min(times).isoformat() if times else None,
                "end": max(times).isoformat() if times else None,
            },
        }

    async def _llm_analyze(self, entries: List[LogEntry], stats: Dict) -> AnalysisResult:
        """Call LLM API for analysis."""
        log_snippet = "\n".join(f"[{e.level or '?'}] {e.message}" for e in entries[:100])

        prompt = (
            "You are a senior backend SRE engineer analyzing application logs. "
            "Given the following log entries, respond ONLY with valid JSON (no markdown, no extra text):\n"
            "{\"summary\": \"2-3 sentence plain-English summary of what happened\", "
            "\"root_causes\": [\"likely cause 1\", \"likely cause 2\"], "
            "\"suggestions\": [\"fix suggestion 1\", \"fix suggestion 2\", \"fix suggestion 3\"]}\n\n"
            f"Log entries:\n{log_snippet}"
        )

        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.2, "num_predict": 400},
        }

        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(f"{self.api_base}/generate", json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()
            text = data.get("response", "").strip()

        import json as _json
        # Strip markdown code blocks
        text = text.strip("`")
        if text.startswith("json"):
            text = text[4:]
        result = _json.loads(text.strip())
        return AnalysisResult(
            summary=result.get("summary", "Analysis complete."),
            root_causes=result.get("root_causes", []),
            suggestions=result.get("suggestions", []),
            stats=stats,
        )

    def _rule_based_analyze(self, entries: List[LogEntry], stats: Dict) -> AnalysisResult:
        """Rule-based fallback when LLM is unavailable."""
        errors = [e for e in entries if LEVEL_ORDER.get(e.level, 99) <= 1]
        warnings = [e for e in entries if LEVEL_ORDER.get(e.level, 99) == 2]
        fatal_count = stats["by_level"].get("FATAL", 0)
        error_count = stats["by_level"].get("ERROR", 0)

        # Extract common patterns
        messages = [e.message for e in entries]
        pattern_counts: Dict[str, int] = {}
        for msg in messages:
            key = msg[:80]
            pattern_counts[key] = pattern_counts.get(key, 0) + 1
        top_patterns = sorted(pattern_counts.items(), key=lambda x: -x[1])[:3]

        summary_parts = []
        if fatal_count > 0:
            summary_parts.append(f"{fatal_count} FATAL event(s) detected — immediate attention required.")
        if error_count > 0:
            summary_parts.append(f"{error_count} ERROR(s) found in the log.")
        if not summary_parts:
            summary_parts.append("No critical issues found. System appears healthy.")

        summary = " ".join(summary_parts)
        root_causes = [f"Pattern \"{p[0][:60]}...\" appeared {p[1]} times" for p in top_patterns if p[1] > 1]
        suggestions = [
            "Check the FATAL/ERROR entries above for root cause details.",
            "Review application configuration and resource limits.",
            "Verify network connectivity and external service availability.",
        ]
        return AnalysisResult(summary=summary, root_causes=root_causes, suggestions=suggestions, stats=stats)
