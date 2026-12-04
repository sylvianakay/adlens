"""App settings, read from the .env file in the repo root."""

from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/app/config.py -> parents[2] is the repo root
REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=REPO_ROOT / ".env", extra="ignore")

    database_path: str = "backend/adlens.db"
    data_dir: str = "data"
    # ECB reference rate: 1 EUR = eur_usd_rate USD. USD amounts are divided by it.
    eur_usd_rate: float = 1.0957
    # Make the mocked campaign creation fail on one platform, to show that the other still works
    simulate_failure: Literal["none", "google", "meta"] = "none"

    @property
    def database_file(self) -> Path:
        return REPO_ROOT / self.database_path

    @property
    def data_path(self) -> Path:
        return REPO_ROOT / self.data_dir


settings = Settings()
