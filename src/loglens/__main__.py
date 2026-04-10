"""CLI entry point for LogLens AI."""
import asyncio
import json
from pathlib import Path

import click
from rich.console import Console

from loglens.parser import LogParser
from loglens.classifier import SeverityClassifier
from loglens.analyzer import LLMAnalyzer
from loglens.reporter import ReportGenerator
from loglens.config import ConfigManager


console = Console()
config_manager = ConfigManager()


@click.group()
@click.option('--config', default='config.yaml', help='Path to configuration file')
@click.pass_context
def main(ctx: click.Context, config: str):
    """LogLens AI - Local LLM-powered log analysis engine."""
    ctx.ensure_object(dict)
    ctx.obj['config'] = config_manager.load(config)


@main.command()
@click.argument('logfile', type=click.Path(exists=True))
@click.pass_context
def analyze(ctx: click.Context, logfile: str):
    """Analyze a log file and print report to console."""
    config = ctx.obj['config']
    
    console.print(f"[bold blue]Parsing log file: {logfile}[/bold blue]")
    
    # Parse log file
    parser = LogParser()
    entries = parser.parse_file(logfile)
    
    console.print(f"[green]Parsed {len(entries)} log entries[/green]")
    
    # Classify severity
    classifier = SeverityClassifier()
    entries = classifier.classify(entries)
    
    # Analyze with LLM
    analyzer = LLMAnalyzer(config)
    result = asyncio.run(analyzer.analyze_entries(entries, config))
    
    # Generate and print report
    reporter = ReportGenerator()
    reporter.generate_report(result, format='rich')


@main.command()
@click.option('--host', default='0.0.0.0', help='Server host')
@click.option('--port', default=8080, type=int, help='Server port')
@click.pass_context
def serve(ctx: click.Context, host: str, port: int):
    """Start HTTP server for log analysis."""
    import aiohttp
    from aiohttp import web
    
    config = ctx.obj['config']
    parser = LogParser()
    classifier = SeverityClassifier()
    analyzer = LLMAnalyzer(config)
    reporter = ReportGenerator()
    
    async def handle_analyze(request: web.Request) -> web.Response:
        try:
            log_content = await request.text()
            lines = log_content.strip().split('\n')
            entries = parser.parse_lines(lines)
            entries = classifier.classify(entries)
            result = await analyzer.analyze_entries(entries, config)
            
            return web.json_response({
                'summary': result.summary,
                'root_causes': result.root_causes,
                'suggestions': result.suggestions,
                'stats': result.stats
            })
        except Exception as e:
            return web.json_response({'error': str(e)}, status=500)
    
    app = web.Application()
    app.router.add_post('/analyze', handle_analyze)
    
    console.print(f"[bold green]Starting server on {host}:{port}[/bold green]")
    web.run_app(app, host=host, port=port)


@main.command()
@click.argument('logfile', type=click.Path(exists=True))
@click.option('--format', type=click.Choice(['json', 'markdown']), default='json', help='Export format')
@click.option('--output', type=click.Path(), help='Output file path')
@click.pass_context
def export(ctx: click.Context, logfile: str, format: str, output: str):
    """Export analysis report as JSON or markdown."""
    config = ctx.obj['config']
    
    parser = LogParser()
    entries = parser.parse_file(logfile)
    classifier = SeverityClassifier()
    entries = classifier.classify(entries)
    analyzer = LLMAnalyzer(config)
    result = asyncio.run(analyzer.analyze_entries(entries, config))
    
    reporter = ReportGenerator()
    
    if output:
        if format == 'json':
            reporter.export_json(result, output)
        else:
            reporter.export_markdown(result, output)
        console.print(f"[green]Report exported to {output}[/green]")
    else:
        if format == 'json':
            console.print_json(json.dumps({
                'summary': result.summary,
                'root_causes': result.root_causes,
                'suggestions': result.suggestions,
                'stats': result.stats
            }))
        else:
            console.print(reporter.export_markdown(result, None))


if __name__ == '__main__':
    main()