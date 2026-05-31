from functools import lru_cache
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[1]
SAMPLE_DATA_DIR = ROOT_DIR / "sample_data"
PATIENT_DATA_DIR = SAMPLE_DATA_DIR / "patients"
OUTPUTS_DIR = ROOT_DIR / "outputs"

load_dotenv(ROOT_DIR / ".env")


class Settings(BaseSettings):
    """Runtime configuration loaded from environment variables only."""

    openai_api_key: Optional[str] = Field(default=None, alias="OPENAI_API_KEY")
    data_mode: str = Field(default="local", alias="DATA_MODE")
    fhir_base_url: Optional[str] = Field(default=None, alias="FHIR_BASE_URL")
    fhir_access_token: Optional[str] = Field(default=None, alias="FHIR_ACCESS_TOKEN")
    epic_client_id: Optional[str] = Field(default=None, alias="EPIC_CLIENT_ID")
    epic_client_secret: Optional[str] = Field(default=None, alias="EPIC_CLIENT_SECRET")
    epic_redirect_uri: str = Field(
        default="http://localhost:8000/callback",
        alias="EPIC_REDIRECT_URI",
    )

    model_config = SettingsConfigDict(env_file=ROOT_DIR / ".env", extra="ignore")

    @property
    def use_local_data(self) -> bool:
        return self.data_mode.lower() == "local"

    @property
    def ai_enabled(self) -> bool:
        return bool(self.openai_api_key)


@lru_cache
def get_settings() -> Settings:
    return Settings()
