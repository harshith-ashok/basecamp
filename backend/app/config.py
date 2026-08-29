from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=REPO_ROOT / ".env", extra="ignore")

    vault_api_url: str = "https://127.0.0.1:27124"
    vault_api_key: str = ""

    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5-coder:7b"

    vapid_public_key: str = ""
    vapid_private_key: str = ""
    vapid_subject: str = "mailto:example@example.com"

    database_url: str = f"sqlite+aiosqlite:///{REPO_ROOT / 'backend' / 'app.db'}"


settings = Settings()
