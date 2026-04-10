# LogLens AI

![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)
![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)
![Version 0.1.0](https://img.shields.io/badge/version-0.1.0-orange.svg)

LogLens AI is a local LLM-powered log analysis engine. You drop in any plain-text or JSON log file and it automatically classifies error severity (FATAL/WARN/INFO/DEBUG), extracts stack traces, identifies root-cause patterns using pattern matching + LLM inference, and generates actionable fix suggestions. No data leaves your machine — everything runs locally via Ollama or compatible OpenAI-style API.

## Features

- **Automatic Log Parsing**: Detects and parses multiple log formats (JSON, Nginx, Syslog, generic)
- **Severity Classification**: Automatically classifies log entries by severity level (FATAL, ERROR, WARN, INFO, DEBUG)
- **LLM-Powered Analysis**: Uses local LLM (Ollama) or OpenAI-compatible API to analyze logs and generate insights
- **Root Cause Detection**: Identifies patterns and suggests fixes based on error patterns
- **REST API Server**: Run as a service to accept log analysis requests via HTTP
- **Multiple Export Formats**: Export reports as Rich console output, JSON, or Markdown
- **Full Local Processing**: All analysis runs locally - your logs never leave your machine

## Architecture

```
┌──────────┐    ┌─────────┐    ┌───────────┐    ┌─────────────┐    ┌────────┐
│ Log File │───▶│ Parser  │───▶│ Classifier│───▶│ LLM Analyzer│───▶│ Report │
└──────────┘    └─────────┘    └───────────┘    └─────────────┘    └────────┘
   (Input)      (Extracts      (Assigns        (Generates         (Output)
                  timestamp,    severity         insights &
                  level,        levels)          suggestions)
                  message)
```

## Quick Start

### Installation

```bash
# Clone or download the project
cd loglens-ai

# Install dependencies
pip install -r requirements.txt

# Install in editable mode (optional)
pip install -e .
```

### Configuration

Copy the example configuration and customize:

```bash
cp config.example.yaml config.yaml
```

Edit `config.yaml` to set your LLM provider and model:

```yaml
llm:
  provider: "ollama"  # or "openai"
  model: "qwen2.5:7b"
  api_base: "http://localhost:11434/v1"
  api_key: ""  # leave empty for ollama
```

### Usage

#### Analyze a log file

```bash
python -m loglens analyze /path/to/your.log
```

#### Start the API server

```bash
python -m loglens serve
```

The server will start on `http://0.0.0.0:8080`. Send POST requests to `/analyze`:

```bash
curl -X POST http://localhost:8080/analyze \
  -H "Content-Type: text/plain" \
  -d "$(cat your.log)"
```

#### Export report

```bash
python -m loglens export /path/to/your.log --format json --output report.json
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `LOGLENS_MODEL` | LLM model name | `qwen2.5:7b` |
| `LOGLENS_API_BASE` | API base URL | `http://localhost:11434/v1` |
| `LOGLENS_API_KEY` | API key (optional for Ollama) | (empty) |
| `LOGLENS_CONFIG` | Path to config file | `config.yaml` |

## Supported Log Formats

- **JSON Logs**: Standard JSON log lines with level, timestamp, message fields
- **Nginx Logs**: Combined/access log format
- **Syslog**: Standard syslog format (RFC 3164/5424)
- **Generic Logs**: Auto-detects timestamp + level + message patterns

## Requirements

- Python 3.10+
- Ollama (for local LLM) or OpenAI API key (optional)
- See `requirements.txt` for Python dependencies