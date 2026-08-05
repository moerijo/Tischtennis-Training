from pathlib import Path
import yaml
from typing import Any

def load_config(path: str = "config.yaml") -> dict:
    """Load YAML config file with defaults"""
    config_path = Path(path)

    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")

    with open(config_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f) or {}

    # Ensure required sections exist
    config.setdefault("scraper", {})
    config.setdefault("logging", {})
    config.setdefault("archive", {})

    # Apply defaults
    config["scraper"].setdefault("delay_between_requests", 3)
    config["scraper"].setdefault("request_jitter", 1)
    config["scraper"].setdefault("request_timeout", 30)
    config["scraper"].setdefault("user_agent",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")

    config["logging"].setdefault("level", "INFO")
    config["logging"].setdefault("console_output", True)

    config["archive"].setdefault("base_path", "data/archive")
    config["archive"].setdefault("auto_categorize", True)

    return config
