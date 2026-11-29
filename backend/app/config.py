"""Application configuration and Google ADK / Vertex AI environment setup."""

import os
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables or .env."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    google_genai_use_vertexai: bool = True
    google_cloud_project: str = "opportunityops"
    google_cloud_location: str = "global"
    gemini_model: str = "gemini-3-flash-preview"
    google_api_key: str = ""
    allowed_origins: str = "*"

    def apply_adk_env(self) -> None:
        """Propagate settings into os.environ for google-adk and google-genai."""
        if self.google_api_key and not self.google_genai_use_vertexai:
            os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "FALSE"
            os.environ["GOOGLE_API_KEY"] = self.google_api_key
        else:
            os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "TRUE" if self.google_genai_use_vertexai else "FALSE"
            os.environ["GOOGLE_CLOUD_PROJECT"] = self.google_cloud_project
            os.environ["GOOGLE_CLOUD_LOCATION"] = self.google_cloud_location


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance and configure ADK environment."""
    settings = Settings()
    settings.apply_adk_env()
    return settings
