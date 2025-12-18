"""Application configuration using pydantic-settings."""

from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # OpenAI Configuration
    openai_api_key: str = Field(..., alias="OPENAI_API_KEY")
    agent_model: str = Field(default="gpt-4o", alias="AGENT_MODEL")

    # Microsoft Graph API Configuration
    ms_client_id: str = Field(..., alias="MS_CLIENT_ID")
    ms_client_secret: Optional[str] = Field(default=None, alias="MS_CLIENT_SECRET")
    ms_tenant_id: str = Field(default="common", alias="MS_TENANT_ID")

    # Agent Configuration
    max_emails_to_process: int = Field(default=10, alias="MAX_EMAILS_TO_PROCESS")
    auto_send_responses: bool = Field(default=False, alias="AUTO_SEND_RESPONSES")

    # Microsoft Graph Scopes
    @property
    def ms_scopes(self) -> list[str]:
        """Required Microsoft Graph API scopes."""
        return [
            "User.Read",
            "Mail.Read",
            "Mail.ReadWrite",
            "Mail.Send",
        ]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


# Global settings instance
settings = Settings()
