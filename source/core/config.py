"""Settings read from source/.env. Shared by the app and the command line."""
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

SOURCE_DIR = Path(__file__).resolve().parents[1]


class ConfigError(Exception):
    """A setting is missing. The message says how to fix it."""


@dataclass(frozen=True)
class Settings:
    api_key: str
    model_name: str


def load_settings() -> Settings:
    # utf-8-sig tolerates the byte-order mark some Windows editors add
    load_dotenv(SOURCE_DIR / ".env", encoding="utf-8-sig")
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model_name = os.getenv("MODEL_NAME", "").strip()
    if not api_key or api_key == "your-api-key-here":
        raise ConfigError(
            "GEMINI_API_KEY is missing. Copy source/.env.example to source/.env "
            "and add your key."
        )
    if not model_name:
        raise ConfigError("MODEL_NAME is missing. Add it to source/.env.")
    return Settings(api_key=api_key, model_name=model_name)
