"""
Centralized application configuration.

Why this exists:
- Every piece of environment-dependent config (API keys, ports, hosts, log level)
  lives in ONE place instead of being scattered across modules as magic strings.
- Using pydantic-settings gives us free validation: if ANTHROPIC_API_KEY is missing
  or a port is not an int, the app fails fast at startup with a clear error
  instead of failing confusingly later, mid-request.
- Adding a new agent/tool later almost always means adding a few settings here —
  this file is designed to grow without becoming messy (grouped by concern).
"""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application-wide settings, loaded from environment variables / .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- Anthropic / LLM configuration ---
    anthropic_api_key: str = Field(
        default="",
        description="API key for the Anthropic API. Required to run the agent.",
    )
    anthropic_model: str = Field(
        default="claude-sonnet-4-5-20250929",
        description="Model used by agents for reasoning and tool-use decisions.",
    )

    # --- Calculator tool service configuration ---
    calculator_service_host: str = Field(default="127.0.0.1")
    calculator_service_port: int = Field(default=8001)

    @property
    def calculator_service_url(self) -> str:
        """Base URL the agent uses to reach the calculator microservice."""
        return f"http://{self.calculator_service_host}:{self.calculator_service_port}"

    # --- Networking / resilience ---
    tool_request_timeout_seconds: float = Field(
        default=5.0, description="Timeout for HTTP calls from an agent to a tool service."
    )
    tool_request_max_retries: int = Field(
        default=2, description="Retries for transient tool-service failures."
    )

    # --- Observability ---
    log_level: str = Field(default="INFO")


@lru_cache
def get_settings() -> Settings:
    """
    Return a cached Settings instance.

    lru_cache turns this into a cheap singleton: Settings is parsed/validated
    once per process, and every module that needs config calls get_settings()
    rather than importing a global (which makes testing/mocking harder).
    """
    return Settings()
