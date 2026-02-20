import os
import yaml
from pathlib import Path
from dotenv import load_dotenv


class Config:
    _instance = None
    _config = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if self._config is None:
            self._load()

    def _load(self):
        project_root = Path(__file__).parent.parent
        load_dotenv(project_root / ".env")

        config_path = project_root / "config.yaml"
        with open(config_path, "r") as f:
            self._config = yaml.safe_load(f)

        self._resolve_env_vars(self._config)

    def _resolve_env_vars(self, obj):
        if isinstance(obj, dict):
            for key, value in obj.items():
                if (
                    isinstance(value, str)
                    and value.startswith("${")
                    and value.endswith("}")
                ):
                    env_var = value[2:-1]
                    obj[key] = os.getenv(env_var, "")
                elif isinstance(value, (dict, list)):
                    self._resolve_env_vars(value)
        elif isinstance(obj, list):
            for i, item in enumerate(obj):
                if isinstance(item, (dict, list)):
                    self._resolve_env_vars(item)

    @property
    def openrouter(self):
        return self._config.get("openrouter") or {}

    @property
    def email(self):
        return self._config.get("email") or {}

    @property
    def reports(self):
        return self._config.get("reports") or {}


def get_config():
    return Config()
