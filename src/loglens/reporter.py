"""Report generator with rich console, JSON and markdown export."""
import json
from pathlib import Path
from typing import Optional
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from loglens.analyzer import AnalysisResult
from loglens.classifier import LEVEL_ORDER

console = Console()

class ReportGenerator:
    """Generate and export analysis reports."""

    def generate_report(self, result: AnalysisResult, format: str = "rich") -> None:
        """Print a formatted report to the console."""
        if format == "rich":
            self._rich_report(result)
        elif format == "json":
            console.print_json(json.dumps({
                "summary": result.summary,
                "root_causes": result.root_causes,
                "suggestions": result.suggestions,
                "stats": result.stats,
            }, ensure_ascii=False, indent=2))
        else:
            console.print(result.summary)

    def _rich_report(self, result: AnalysisResult) -> None:
        """Pretty print using Rich library."""
        # Header
        console.print(Panel(
            f"[bold cyan]LogLens AI Analysis Report[/bold cyan]",
            border_style="cyan",
        ))

        # Stats table
        stats = result.stats
        table = Table(title="Log Statistics", show_header=True, header_style="bold magenta")
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="green")
        table.add_row("Total Entries", str(stats.get("total", 0)))
        for level, count in stats.get("by_level", {}).items():
            emoji = {"FATAL": "🔴", "ERROR": "🟠", "WARN": "🟡", "INFO": "🔵", "DEBUG": "⚪"}.get(level, "⚪")
            table.add_row(f"{emoji} {level}", str(count))
        if stats.get("time_range", {}).get("start"):
            tr = stats["time_range"]
            table.add_row("Time Range", f"{tr['start'][:19]} → {tr['end'][:19]}")
        console.print(table)

        # Summary
        console.print(Panel(result.summary, title="[bold]Summary[/bold]", border_style="green"))

        # Root causes
        if result.root_causes:
            causes_text = "\n".join(f"• {c}" for c in result.root_causes)
            console.print(Panel(causes_text, title="[bold]Root Causes[/bold]", border_style="yellow"))

        # Suggestions
        if result.suggestions:
            suggestions_text = "\n".join(f"• {s}" for s in result.suggestions)
            console.print(Panel(suggestions_text, title="[bold]Fix Suggestions[/bold]", border_style="blue"))

    def export_json(self, result: AnalysisResult, path: str) -> None:
        """Export report as JSON file."""
        data = {
            "summary": result.summary,
            "root_causes": result.root_causes,
            "suggestions": result.suggestions,
            "stats": result.stats,
        }
        Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def export_markdown(self, result: AnalysisResult, path: Optional[str]) -> str:
        """Export report as Markdown string/file."""
        lines = [
            "# LogLens AI Analysis Report",
            "",
            "## Statistics",
            f"- **Total Entries**: {result.stats.get('total', 0)}",
        ]
        for level, count in result.stats.get("by_level", {}).items():
            lines.append(f"  - **{level}**: {count}")
        lines += ["", "## Summary", "", result.summary, ""]
        if result.root_causes:
            lines += ["## Root Causes", ""] + [f"- {c}" for c in result.root_causes] + [""]
        if result.suggestions:
            lines += ["## Fix Suggestions", ""] + [f"- {s}" for s in result.suggestions] + [""]
        text = "\n".join(lines)
        if path:
            Path(path).write_text(text, encoding="utf-8")
        return text
