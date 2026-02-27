import yaml
from pathlib import Path


def load_websites() -> list[dict]:
    config_path = Path(__file__).parent / "websites.yaml"
    with open(config_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data.get("websites", [])
