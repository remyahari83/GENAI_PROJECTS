import yaml
from pathlib import Path


def load_config(config_path="config.yaml"):

    project_root = Path(__file__).resolve().parents[2]

    config_path = Path(config_path)

    if not config_path.is_absolute():

        if config_path.parts[0] != "config":
            config_path = project_root / "config" / config_path
        else:
            config_path = project_root / config_path

    if not config_path.exists():
        raise FileNotFoundError(
            f"Configuration file not found: {config_path}"
        )

    with open(config_path, "r", encoding="utf-8") as file:
        return yaml.safe_load(file)