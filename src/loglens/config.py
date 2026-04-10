"""Configuration manager for LogLens AI."""
import os
import yaml
from pathlib import Path
from typing import Any, Dict

DEFAULT_CONFIG: Dict[str, Any] = {
    "llm": {
        "provider": "ollama",
        "model": os.getenv("LOGLENS_MODEL", "qwen2.5:7b"),
        "api_base": os.getenv("LOGLENS_API_BASE", "http://localhost:11434/v1"),
        "api_key": os.getenv("LOGLENS_API_KEY", ""),
    },
    "analysis": {
        "max_entries": 500,
        "severity_threshold": "WARN",
    },
    "output": {
        "format": "rich",
        "report_path": "./report.md",
    },
    "server": {
        "host": "0.0.0.0",
        "port": 8080,
    },
}

class ConfigManager:
    """Load and merge config from YAML + environment variables."""

    def load(self, path: str = "config.yaml") -> Dict[str, Any]:
        cfg = dict(DEFAULT_CONFIG)
        p = Path(path)
        if p.exists():
            user_cfg = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
            cfg = self._deep_merge(cfg, user_cfg)
        # Env overrides
        if os.getenv("LOGLENS_MODEL"):
            cfg["llm"]["model"] = os.getenv("LOGLENS_MODEL")
        if os.getenv("LOGLENS_API_BASE"):
            cfg["llm"]["api_base"] = os.getenv("LOGLENS_API_BASE")
        if os.getenv("LOGLENS_API_KEY"):
            cfg["llm"]["api_key"] = os.getenv("LOGLENS_API_KEY")
        return cfg

    def _deep_merge(self, base: Dict, override: Dict) -> Dict:
        result = dict(base)
        for k, v in override.items():
            if isinstance(v, dict) and k in result:
                result[k] = self._deep_merge(result[k], v)
            else:
                result[k] = v
        return result
