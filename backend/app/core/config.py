from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "JobPilot AI"
    environment: str = "development"
    database_url: str = "sqlite:///./jobpilot.db"
    jwt_secret: str = "CHANGE-ME-IN-PRODUCTION"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 60 * 24

    # Choose the LLM backend without changing application services.
    llm_provider: Literal["ollama", "litellm"] = "ollama"

    # Local Ollama configuration. Defaults match the model installed for development.
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen3-fast:latest"
    ollama_timeout_seconds: float = 180.0

    # LiteLLM configuration is retained for hosted providers or a LiteLLM proxy.
    litellm_model: str = "nvidia/nemotron-3.5-lightning:free"
    litellm_api_key: str | None = None
    litellm_api_base: str | None = None
    litellm_timeout_seconds: float = 120.0

    max_resume_mb: int = 5
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
